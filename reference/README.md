# Supplied Simulink reference (BPSK, not FSK)

The supplied `bpsk1.slx` model was inspected as a Simulink package. Its embedded metadata identifies MATLAB R2025a. Its blocks include a random integer generator, BPSK baseband modulator/demodulator, AWGN channel, SISO fading channel, reciprocal/product blocks, scope, error-rate calculation and workspace logging.

It is **not** the ADC–FSK model. It has no audio input/ADC stage or FSK modulator, and its configured AWGN dialog refers to an `EbNo` workspace variable in its stored parameters. The model is preserved as supplied rather than altered or falsely described as an FSK experiment. Its embedded metadata and original attribution remain intact. No BPSK simulation has been rerun here.

![Embedded thumbnail from the BPSK model](../figures/bpsk-reference-model.png)

The separate ADC/BFSK reference implementation is in [src/adc_fsk.py](../src/adc_fsk.py) and [matlab/adc_fsk_audio.m](../matlab/adc_fsk_audio.m).
