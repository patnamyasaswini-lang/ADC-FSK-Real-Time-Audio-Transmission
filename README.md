# Design and Implementation of an ADC with FSK Modulation for Real-Time Audio Transmission

An educational communication-system project demonstrating analog-to-digital conversion (ADC), binary frequency-shift keying (BFSK), transmission through an additive white Gaussian noise (AWGN) channel, demodulation and audio reconstruction.

**Scope:** The provided Simulink file is a separate BPSK reference, not an ADC–FSK schematic. To make the requested ADC–FSK design reproducible, this repository includes a newly prepared offline Python simulation and a supplemental MATLAB implementation. The recorded results are from the Python simulation, not a physical real-time communication system or a MATLAB/Simulink run.

## System architecture

```text
Audio samples -> 8-bit ADC -> Bit serialization -> BFSK modulation
                                                     |
                                                AWGN channel
                                                     |
Audio reconstruction <- PCM decoding <- BFSK energy detector
```

1. **Sampling and quantization:** Represent a band-limited audio signal at 8 kHz with 256 quantization levels.
2. **Serialization:** Encode each quantized sample as eight MSB-first bits.
3. **BFSK modulation:** Encode bit 0 and bit 1 with two distinct, orthogonal carrier frequencies.
4. **Channel:** Simulate additive Gaussian noise at several sample SNR values.
5. **Demodulation:** Apply I/Q energy correlation, assuming known symbol timing.
6. **Reconstruction:** Group received bits into bytes and map them to audio sample values.

The audio reconstruction is a digital sample sequence (a DAC-equivalent model), not measured analog DAC hardware.

## Simulation parameters

| Parameter | Value |
|---|---:|
| Audio sample rate | 8 kHz |
| ADC resolution | 8 bits |
| Quantization levels | 256 |
| Uncoded raw payload rate | 64 kbps |
| Samples per FSK symbol | 16 |
| Simulated channel sampling rate | 1.024 MHz |
| Frequency for bit 0 | 64 kHz |
| Frequency for bit 1 | 128 kHz |
| Default input | 0.5-second, 440 Hz test tone |
| Channel model | AWGN |
| Receiver | Noncoherent I/Q energy correlation |

The carrier frequencies are simulation parameters chosen for orthogonality within each symbol; they are not audio-playback frequencies. The 64 kbps payload excludes synchronization, framing and coding overhead.

## Results

The Python simulation transmitted **32,000 bits**. The noiseless channel recovered every bit. For the seeded AWGN run the following measured BER values were observed:

| Sample SNR (dB) | Bit errors / 32,000 | BER |
|---:|---:|---:|
| -12 | 12,561 | 0.39253125 |
| -8 | 8,518 | 0.26618750 |
| -4 | 3,289 | 0.10278125 |
| 0 | 285 | 0.00890625 |
| 4 | 0 | 0 observed |
| 8 | 0 | 0 observed |
| 12 | 0 | 0 observed |

The normalized ADC quantization RMSE was **0.002186**. At the selected 8 dB sample SNR, reconstruction RMSE was the same as quantization RMSE, with no bit errors observed.

Zero observed errors in a finite test do not establish a truly zero BER. SNR here is **per channel sample**, not Eb/N0.

![ADC, BFSK and recovered audio waveforms](figures/adc-fsk-waveforms.png)

![Measured BER versus sample SNR](figures/ber-vs-snr.png)

- [Simulation log](results/simulation-log.txt)
- [BER data](results/ber.csv)
- [Detailed metrics](results/metrics.json)
- [Input test tone](results/input_test_tone.wav)
- [Recovered test tone](results/recovered_test_tone.wav)

## Repository files

| File or directory | Purpose |
|---|---|
| [src/adc_fsk.py](src/adc_fsk.py) | Executed Python ADC/BFSK simulation |
| [matlab/adc_fsk_audio.m](matlab/adc_fsk_audio.m) | Supplemental MATLAB implementation |
| [reference/bpsk1.slx](reference/bpsk1.slx) | Supplied BPSK Simulink model, retained as a separate reference |
| [Reference notes](reference/README.md) | Model inspection and provenance |
| [figures](figures/) | Generated plots and embedded reference-model thumbnail |
| [results](results/) | Measured simulation results and audio samples |

## Run the Python simulation

From the repository root:

```bash
python -m pip install -r requirements.txt
python src/adc_fsk.py
```

For a different local audio input, provide an 8 kHz, uncompressed 16-bit PCM WAV:

```bash
python src/adc_fsk.py --input my_audio.wav --output custom_results --figures custom_figures
```

## Run the MATLAB implementation

Add the MATLAB directory to your MATLAB path or open it as the current folder:

```matlab
metrics = adc_fsk_audio();
% With your own 8 kHz audio:
metrics = adc_fsk_audio('my_audio.wav', 'matlab_results');
```

The MATLAB implementation is provided as readable source but was not executed in this environment; random-number generators and individual AWGN measurements may differ from Python. The supplied BPSK Simulink file requires compatible MATLAB/Simulink and Communications Toolbox; open it separately.

## Limitations and next steps

This is an offline sample-domain proof of concept for the real-time-audio objective. It does not demonstrate live microphone capture, synchronization recovery, a physical ADC or DAC, a radio link, or measured real-time latency. A hardware prototype would require an audio input/output interface, clock synchronization, framing/error detection, buffer management and actual throughput/latency testing. The supplied unrelated barrel-shifter PDF is not included.
