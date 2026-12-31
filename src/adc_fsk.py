"""ADC -> binary FSK -> AWGN -> noncoherent FSK receiver -> PCM reconstruction.

The modem is a deterministic, offline educational reference simulation.
It assumes synchronized symbol boundaries; it is not a deployed real-time link.
"""
import argparse
import csv
import json
import wave
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FS_AUDIO = 8_000
ADC_BITS = 8
LEVELS = 2 ** ADC_BITS
BIT_RATE = FS_AUDIO * ADC_BITS
SPS = 16
FS_CHANNEL = BIT_RATE * SPS
F0, F1 = BIT_RATE, 2 * BIT_RATE


def read_audio(path):
    if path is None:
        t = np.arange(FS_AUDIO // 2) / FS_AUDIO
        # An isolated, non-musical laboratory test tone.
        return 0.8 * np.sin(2 * np.pi * 440 * t)
    with wave.open(str(path), "rb") as wav:
        if wav.getsampwidth() != 2 or wav.getframerate() != FS_AUDIO:
            raise ValueError("Use uncompressed signed 16-bit PCM WAV at 8 kHz.")
        channels = wav.getnchannels()
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
    return samples.reshape(-1, channels).mean(axis=1) / 32768.0


def write_audio(path, x):
    integers = np.round(np.clip(x, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(FS_AUDIO)
        wav.writeframes(integers.tobytes())


def adc(x):
    codes = np.floor((np.clip(x, -1, 1) + 1) * (LEVELS - 1) / 2 + 0.5)
    return codes.astype(np.uint8)


def dac(codes):
    return 2.0 * codes.astype(float) / (LEVELS - 1) - 1.0


def templates():
    t = np.arange(SPS) / FS_CHANNEL
    return np.stack([np.cos(2 * np.pi * f * t) for f in (F0, F1)]), np.stack([
        np.sin(2 * np.pi * f * t) for f in (F0, F1)])


def modulate(bits):
    c, _ = templates()
    return c[bits].copy()


def detect(rx):
    c, s = templates()
    energy = (rx @ c.T) ** 2 + (rx @ s.T) ** 2
    return np.argmax(energy, axis=1).astype(np.uint8)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, help="Optional 8 kHz, 16-bit PCM WAV")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "results")
    parser.add_argument("--figures", type=Path, default=Path(__file__).resolve().parents[1] / "figures")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    args.figures.mkdir(parents=True, exist_ok=True)

    x = read_audio(args.input)
    if not x.size:
        raise ValueError("Empty audio input.")
    q = adc(x)
    q_bits = np.unpackbits(q, bitorder="big")
    tx = modulate(q_bits)
    ideal_bits = detect(tx)
    assert np.array_equal(q_bits, ideal_bits), "Noiseless FSK round-trip failed."
    assert np.array_equal(q, np.packbits(ideal_bits, bitorder="big"))
    rng = np.random.default_rng(12)
    noise = rng.normal(size=tx.shape)
    power = np.mean(tx ** 2)
    snrs = [-12, -8, -4, 0, 4, 8, 12]
    records = []
    selected = None
    for snr in snrs:
        rx = tx + noise * np.sqrt(power / 10 ** (snr / 10))
        bits = detect(rx)
        n_errors = int(np.count_nonzero(bits != q_bits))
        records.append({"snr_db_per_channel_sample": snr, "bit_errors": n_errors,
                        "bits": int(q_bits.size), "ber": n_errors / q_bits.size})
        if snr == 8:
            selected = dac(np.packbits(bits, bitorder="big"))
    assert selected is not None
    assert all(0 <= row["ber"] <= 1 for row in records)
    exact_snr = 8
    metrics = {
        "source": "generated 440 Hz laboratory test tone" if args.input is None else "user-provided WAV",
        "audio_sample_rate_hz": FS_AUDIO, "adc_bits": ADC_BITS,
        "bit_rate_bps": BIT_RATE, "channel_sample_rate_hz": FS_CHANNEL,
        "f0_hz": F0, "f1_hz": F1, "samples_per_bit": SPS,
        "audio_samples": int(x.size), "duration_s": x.size / FS_AUDIO,
        "bits": int(q_bits.size), "seed": 12, "noiseless_bit_errors": 0,
        "quantization_rmse": float(np.sqrt(np.mean((x - dac(q)) ** 2))),
        "selected_snr_db_per_channel_sample": exact_snr,
        "selected_reconstruction_rmse": float(np.sqrt(np.mean((x - selected) ** 2))),
        "ber_sweep": records,
    }
    with open(args.output / "ber.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    (args.output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    write_audio(args.output / "input_test_tone.wav", x)
    write_audio(args.output / "recovered_test_tone.wav", selected)

    t_ms = 1000 * np.arange(min(x.size, 160)) / FS_AUDIO
    n = t_ms.size
    fig, axes = plt.subplots(3, 1, figsize=(9, 7), constrained_layout=True)
    axes[0].plot(t_ms, x[:n], label="Input samples", color="#1967a3")
    axes[0].step(t_ms, dac(q)[:n], where="mid", label="8-bit reconstructed levels", color="#e0952d", alpha=.8)
    axes[0].set(ylabel="Amplitude", title="ADC sampling and quantization")
    axes[0].legend(loc="upper right")
    bits_shown = min(8, q_bits.size)
    carrier_us = 1e6 * np.arange(bits_shown * SPS) / FS_CHANNEL
    axes[1].plot(carrier_us, tx[:bits_shown].ravel(), color="#6b439c", marker=".", markersize=2)
    for i in range(bits_shown):
        axes[1].axvline(1e6 * i / BIT_RATE, linestyle=":", color="#8295a3", linewidth=.7)
        axes[1].text(1e6 * (i + .5) / BIT_RATE, 1.15, str(q_bits[i]), ha="center", fontsize=9)
    axes[1].set(xlabel="Time (µs)", ylabel="Amplitude", title="BFSK carrier: frequency selected by each bit", ylim=(-1.2, 1.4))
    axes[2].plot(t_ms, x[:n], label="Input", color="#1967a3")
    axes[2].plot(t_ms, selected[:n], "--", label="Recovered at 8 dB sample SNR", color="#218b67")
    axes[2].set(xlabel="Time (ms)", ylabel="Amplitude", title="Received audio reconstruction")
    axes[2].legend(loc="upper right")
    for ax in axes:
        ax.grid(alpha=.2)
    fig.savefig(args.figures / "adc-fsk-waveforms.png", dpi=125)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 4), constrained_layout=True)
    actual_ber = np.array([r["ber"] for r in records])
    floor = 0.5 / q_bits.size
    shown = np.maximum(actual_ber, floor)
    ax.semilogy(snrs, shown, "o-", color="#1967a3")
    for snr, b, shown_b in zip(snrs, actual_ber, shown):
        if b == 0:
            ax.annotate("0 observed", (snr, shown_b), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=8)
    ax.set(xlabel="AWGN sample SNR (dB)", ylabel="Bit error rate", title="Measured BER (finite simulated data)")
    ax.grid(True, which="both", alpha=.25)
    fig.savefig(args.figures / "ber-vs-snr.png", dpi=125)
    plt.close(fig)

    print("PASS: noiseless ADC/FSK round trip recovered all", q_bits.size, "bits.")
    print("ADC quantization RMSE:", f'{metrics["quantization_rmse"]:.6f}')
    print("SNR (dB)   Errors / bits      BER")
    for r in records:
        print(f'{r["snr_db_per_channel_sample"]:>8}   {r["bit_errors"]:>5} / {r["bits"]}     {r["ber"]:.8f}')
    print("8 dB recovered audio RMSE:", f'{metrics["selected_reconstruction_rmse"]:.6f}')


if __name__ == "__main__":
    main()
