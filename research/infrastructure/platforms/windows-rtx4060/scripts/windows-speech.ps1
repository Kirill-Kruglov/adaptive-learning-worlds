# Measure an installed Windows desktop voice with synthetic text and in-memory PCM.
param(
    [string]$Culture = 'en-US'
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$synth = [System.Speech.Synthesis.SpeechSynthesizer]::new()
try {
    $voice = $synth.GetInstalledVoices() |
        Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -eq $Culture } |
        Select-Object -First 1
    if (-not $voice) {
        throw "No enabled Windows desktop speech voice for $Culture."
    }
    $synth.SelectVoice($voice.VoiceInfo.Name)
    $text = 'A frog sits on a lily pad. The wind moves the reeds. Can you see the ripples?'
    $format = [System.Speech.AudioFormat.SpeechAudioFormatInfo]::new(
        22050,
        [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,
        [System.Speech.AudioFormat.AudioChannel]::Mono
    )
    $trials = @(foreach ($iteration in 0..3) {
        $stream = [IO.MemoryStream]::new()
        try {
            $synth.SetOutputToAudioStream($stream, $format)
            $timer = [Diagnostics.Stopwatch]::StartNew()
            $synth.Speak($text)
            $timer.Stop()
            $synth.SetOutputToNull()
            $duration = $stream.Length / $format.AverageBytesPerSecond
            if ($duration -le 0) {
                throw 'Synthetic speech produced no samples.'
            }
            [pscustomobject]@{
                wall_seconds = $timer.Elapsed.TotalSeconds
                audio_seconds = $duration
                audio_seconds_per_wall_second = $duration / $timer.Elapsed.TotalSeconds
            }
        } finally {
            $stream.Dispose()
        }
    })
    $timedTrials = @($trials | Select-Object -Skip 1)
    $median = ($timedTrials | Sort-Object wall_seconds)[1]
    [pscustomobject]@{
        workload = 'windows-speech'
        voice = $voice.VoiceInfo.Name
        culture = $Culture
        sample_rate_hz = $format.SamplesPerSecond
        warmup = $trials[0]
        median_seconds = $median.wall_seconds
        median_audio_seconds_per_wall_second = $median.audio_seconds_per_wall_second
        peak_host_working_set_mib = [math]::Round([Diagnostics.Process]::GetCurrentProcess().PeakWorkingSet64 / 1MB, 2)
        trials = $timedTrials
    } | ConvertTo-Json -Depth 4
} finally {
    $synth.Dispose()
}
