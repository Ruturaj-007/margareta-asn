"""All errors this app can raise. exception_handlers.py turns each one into a JSON reply."""


class SpeechProviderError(Exception):
    """Gnani speech-to-text or text-to-speech failed."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class LLMProviderError(Exception):
    """Groq failed or returned something unusable."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class InvalidAudioError(Exception):
    """The upload is not a readable WAV file."""

    def __init__(self, message: str = "Audio must be a WAV file"):
        super().__init__(message)
        self.message = message


class AudioTooLargeError(Exception):
    """The recording is bigger than we accept."""

    def __init__(self, message: str = "Recording is too long. Please keep it under 30 seconds."):
        super().__init__(message)
        self.message = message


class EmptySessionError(Exception):
    """Feedback was asked for before the student said anything."""

    def __init__(self, message: str = "Say something to Margaret before ending the session."):
        super().__init__(message)
        self.message = message