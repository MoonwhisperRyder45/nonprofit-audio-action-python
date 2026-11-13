import argparse

from nonprofit_service import AudioIntake, transcribe_and_act


def main() -> None:
    parser = argparse.ArgumentParser(description="Store nonprofit audio and route its transcript")
    parser.add_argument("--donor-id", required=True)
    parser.add_argument("--audio-key", required=True)
    parser.add_argument("--transcript", required=True)
    args = parser.parse_args()
    result = transcribe_and_act(AudioIntake(donor_id=args.donor_id, audio_key=args.audio_key, transcript=args.transcript))
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
