function metrics = adc_fsk_audio(inputFile, outputDir)
% ADC_FSK_AUDIO  Offline ADC and binary FSK audio transmission simulation.
%   adc_fsk_audio() generates a laboratory test tone.
%   adc_fsk_audio('audio.wav', 'matlab_results') runs with an 8 kHz WAV.
%   No Communications Toolbox is needed for this script.
%   Symbol timing and carrier frequencies are assumed known by the receiver.
%   This supplemental MATLAB implementation has not been run in MATLAB here.

if nargin < 1, inputFile = ''; end
if nargin < 2, outputDir = 'matlab_results'; end
if ~exist(outputDir, 'dir'), mkdir(outputDir); end

Fs = 8000;
N = 8;
L = 2^N;
Rb = Fs * N;
sps = 16;
FsChannel = Rb * sps;
f0 = Rb;
f1 = 2*Rb;

if isempty(inputFile)
    t = (0:Fs/2-1)' / Fs;
    x = 0.8 * sin(2*pi*440*t);
else
    [x, actualFs] = audioread(inputFile);
    assert(actualFs == Fs, 'Provide an 8 kHz input file.');
    x = mean(x, 2);
end
assert(~isempty(x), 'The input is empty.');
x = min(max(x, -1), 1);
q = uint8(floor((x+1)*(L-1)/2+0.5));

% Pack each 8-bit ADC sample into MSB-first binary data.
B = zeros(length(q), N);
for k = 1:N
    B(:,k) = double(bitget(q, N-k+1));
end
bits = reshape(B.', [], 1);
tbit = (0:sps-1) / FsChannel;
C = [cos(2*pi*f0*tbit); cos(2*pi*f1*tbit)];
S = [sin(2*pi*f0*tbit); sin(2*pi*f1*tbit)];

% Map 0 and 1 to different carrier frequencies.
tx = C(bits+1, :);

% Noncoherent I/Q correlator detector, with known symbol timing.
ideal = detector(tx, C, S);
assert(isequal(ideal, bits), 'Noiseless FSK test failed.');

rng(12, 'twister');
noise = randn(size(tx));
power = mean(tx(:).^2);
snrDb = [-12; -8; -4; 0; 4; 8; 12];
errors = zeros(size(snrDb));
ber = zeros(size(snrDb));
selected = zeros(size(bits));
for k = 1:numel(snrDb)
    rx = tx + sqrt(power / 10^(snrDb(k)/10)) * noise;
    recovered = detector(rx, C, S);
    errors(k) = sum(bits ~= recovered);
    ber(k) = errors(k) / numel(bits);
    if snrDb(k) == 8, selected = recovered; end
end

rMatrix = reshape(selected, N, []).';
rCode = rMatrix * (2.^(N-1:-1:0))';
y = 2*rCode/(L-1)-1;
xq = 2*double(q)/(L-1)-1;
metrics = table(snrDb, errors, repmat(numel(bits),size(snrDb)), ber, ...
    'VariableNames', {'SampleSNR_dB','BitErrors','TotalBits','BER'});
disp(metrics);
fprintf('Noiseless FSK test passed: %d bits.\n', numel(bits));
fprintf('ADC quantization RMSE: %.6f\n', sqrt(mean((x-xq).^2)));
fprintf('Reconstruction RMSE at 8 dB: %.6f\n', sqrt(mean((x-y).^2)));
writetable(metrics, fullfile(outputDir, 'ber.csv'));
audiowrite(fullfile(outputDir, 'input_audio.wav'), x, Fs);
audiowrite(fullfile(outputDir, 'recovered_audio.wav'), y, Fs);
n = min(length(x), 160);
timeMs = 1000*(0:n-1)/Fs;
figure('Name', 'ADC and FSK audio reconstruction');
subplot(2,1,1);
plot(timeMs, x(1:n)); hold on;
stairs(timeMs, xq(1:n));
xlabel('Time (ms)'); ylabel('Amplitude'); grid on;
legend('Input', 'Quantized'); title('ADC sampling and quantization');
subplot(2,1,2);
plot(timeMs, x(1:n)); hold on; plot(timeMs, y(1:n), '--');
xlabel('Time (ms)'); ylabel('Amplitude'); grid on;
legend('Input', 'Recovered at 8 dB');
title('FSK audio reconstruction');
saveas(gcf, fullfile(outputDir,'adc_fsk_waveforms.png'));
figure('Name','BER versus sample SNR');
semilogy(snrDb, max(ber,0.5/numel(bits)), 'o-'); grid on;
xlabel('AWGN sample SNR (dB)'); ylabel('BER');
title('Zero observed BER plotted at half a bit / tested bits');
saveas(gcf, fullfile(outputDir,'ber_vs_snr.png'));
end

function bits = detector(rx, C, S)
    E = (rx*C.').^2 + (rx*S.').^2;
    [~, symbols] = max(E, [], 2);
    bits = symbols - 1;
end
