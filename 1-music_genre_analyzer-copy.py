import os
from dotenv import load_dotenv
import csv
from google import genai
from openai import OpenAI
from mutagen import File as MutagenFile
import time

# Load environment variables from .env file
load_dotenv()

# Configuration:
API_TO_USE = os.environ.get("API_TO_USE", "gemini").lower()
MAX_RETRIES = 5  # Maximum number of retries for API calls
RETRY_DELAY = 20  # Delay in seconds between retries

print(f"Using API: {API_TO_USE.upper()}")

ALLOWED_GENRES = ["Ambient", "Children's music", "Dance", "Electronic", "Hard rock", "House", "Italian pop", "Italian punk", "Italian Rock", "Metal", "Other", "Pop", "Punk", "Rock", "Unknown"]



def get_genre_from_tags(file_path):
    """Reads the genre directly from the file's own audio tags, when present."""
    try:
        audio = MutagenFile(file_path, easy=True)
        if audio and audio.get("genre"):
            tag_genre = audio["genre"][0].strip()
            if tag_genre:
                return tag_genre
    except Exception as e:
        print(f"Could not read tags for {file_path}: {e}")
    return None


def get_genre(filename):
    """Determines the genre of a music file.

    Prefers the genre embedded in the file's own tags; falls back to the
    LLM (constrained to ALLOWED_GENRES) only when no tag is present.

    Args:
        filename (str): The path to the music file.

    Returns:
        str: The predicted genre, or "unknown" if the genre cannot be determined.
    """
    tag_genre = get_genre_from_tags(filename)
    if tag_genre:
        return tag_genre if tag_genre in ALLOWED_GENRES else "Unknown"

    # Try selected API
    if API_TO_USE == "openrouter":
        genre = get_genre_from_openrouter(filename)
    else:
        genre = get_genre_from_gemini(filename)

    if genre not in ALLOWED_GENRES:
        genre = "Unknown"

    return genre


def get_genre_from_openrouter(file_path):
    """Args:
        file_path (str): The path to the music file.

    Returns:
        str: The predicted genre from OpenRouter API.
    """
    print(f"Calling OpenRouter API for file: {file_path}")
    try:
        OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
        if not OPENROUTER_API_KEY:
            raise ValueError("OPENROUTER_API_KEY environment variable must be set.")

        SITE_URL = os.environ.get("SITE_URL", "https://example.com")
        SITE_NAME = os.environ.get("SITE_NAME", "Music Organizer")
        OR_MODEL = os.environ.get("OR_MODEL")
        client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=OPENROUTER_API_KEY,
        )

        # Extract song name and artist from file_path
        filename = os.path.basename(file_path)
        parts = filename.split(" - ")
        if len(parts) > 1:
            song_name = parts[0].strip()
            artist = parts[1].replace(".mp3", "").strip()
        else:
            song_name = filename.replace(".mp3", "").strip()
            artist = "unknown"

        prompt = f"Give the genre of this song ({song_name} by {artist}). Just output the genre, to your best current knowledge. This is the list of allowed genres, so please try to fit the song in one of these: Ambient, Childrens music, Dance, Electronic, Hard rock, House, Italian pop, Italian punk, Italian Rock, Metal, Other, Pop, Punk, Rock, Unknown. If unknown, just output \"unknown\""
        response = client.chat.completions.create(
            extra_headers={
              "HTTP-Referer": SITE_URL,
              "X-Title": SITE_NAME,
            },
            model=OR_MODEL,
            messages=[
              {"role": "user", "content": prompt}
            ]
        )

        genre = response.choices[0].message.content.strip()
        #time.sleep(4)

        if genre not in ALLOWED_GENRES:
          genre = "Unknown"

        return genre
    except Exception as e:
        if "429" in str(e):
            print("OpenRouter API rate limit exceeded. Retrying...")
            for attempt in range(MAX_RETRIES):
                print(f"Attempt {attempt + 1}/{MAX_RETRIES}")
                time.sleep(RETRY_DELAY)
                try:
                    OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
                    if not OPENROUTER_API_KEY:
                        raise ValueError("OPENROUTER_API_KEY environment variable must be set.")

                    SITE_URL = os.environ.get("SITE_URL", "https://example.com")
                    SITE_NAME = os.environ.get("SITE_NAME", "Music Organizer")
                    OR_MODEL = os.environ.get("OR_MODEL")
                    client = OpenAI(
                        base_url="https://openrouter.ai/api/v1",
                        api_key=OPENROUTER_API_KEY,
                    )

                    # Extract song name and artist from file_path
                    filename = os.path.basename(file_path)
                    parts = filename.split(" - ")
                    if len(parts) > 1:
                        song_name = parts[0].strip()
                        artist = parts[1].replace(".mp3", "").strip()
                    else:
                        song_name = filename.replace(".mp3", "").strip()
                        artist = "unknown"

                    prompt = f"Give the genre of this song ({song_name} by {artist}). Just output the genre, to your best current knowledge. This is the list of allowed genres, so please try to fit the song in one of these: Ambient, Childrens music, Dance, Electronic, Hard rock, House, Italian pop, Italian punk, Italian Rock, Metal, Other, Pop, Punk, Rock, Unknown. If unknown, just output \"unknown\""
                    response = client.chat.completions.create(
                        extra_headers={
                          "HTTP-Referer": SITE_URL,
                          "X-Title": SITE_NAME,
                        },
                        model=OR_MODEL,
                        messages=[
                          {"role": "user", "content": prompt}
                        ]
                    )

                    genre = response.choices[0].message.content.strip()
                    if genre not in ALLOWED_GENRES:
                      genre = "Unknown"
                    return genre  # Return if successful
                except Exception as inner_e:
                    print(f"Retry failed: {inner_e}")
            print("Max retries reached. Returning unknown.")
            return "unknown"
        else:
            print(f"Error calling OpenRouter API: {e}")
            return "unknown"


def get_genre_from_gemini(file_path):
    """Args:
        file_path (str): The path to the music file.

    Returns:
        str: The predicted genre from Gemini API.
    """
    # In a real implementation, this function would call the Gemini API
    print(f"Calling Gemini API for file: {file_path}")
    try:
        # Add your Gemini API call here
        GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY environment variable must be set.")

        client = genai.Client(api_key=GEMINI_API_KEY)

        # Extract song name and artist from file_path
        filename = os.path.basename(file_path)
        parts = filename.split(" - ")
        if len(parts) > 1:
            song_name = parts[0].strip()
            artist = parts[1].replace(".mp3", "").strip()
        else:
            song_name = filename.replace(".mp3", "").strip()
            artist = "unknown"

        prompt = f"Give the genre of this song ({song_name} by {artist}). Just output the genre, to your best current knowledge. This is the list of allowed genres, so please try to fit the song in one of these: Ambient, Childrens music, Dance, Electronic, Hard rock, House, Italian pop, Italian punk, Italian Rock, Metal, Other, Pop, Punk, Rock, Unknown. If unknown, just output \"unknown\""
        response = client.models.generate_content(
            model="gemini-2.0-flash", contents=prompt
        )

        genre = response.text

        time.sleep(4)

        if genre not in ALLOWED_GENRES:
            genre = "Unknown"

        return genre
    except Exception as e:
        if "429" in str(e):
            print("OpenRouter API rate limit exceeded. Retrying...")
            try:
                error_data = e.args[0]  # Access the error message
                reset_timestamp = error_data.get('error', {}).get('metadata', {}).get('headers', {}).get('X-RateLimit-Reset')
                if reset_timestamp:
                    reset_time = int(reset_timestamp) / 1000  # Convert to seconds
                    wait_time = max(reset_time - time.time(), RETRY_DELAY)  # Ensure wait_time is not negative and at least RETRY_DELAY
                    print(f"Waiting {wait_time:.2f} seconds before retrying...")
                else:
                    wait_time = RETRY_DELAY
                    print(f"X-RateLimit-Reset not found in error, waiting {wait_time} seconds...")
            except:
                wait_time = RETRY_DELAY
                print(f"Error parsing rate limit reset, waiting {wait_time} seconds...")

            for attempt in range(MAX_RETRIES):
                print(f"Attempt {attempt + 1}/{MAX_RETRIES}")
                time.sleep(wait_time)
                try:
                    OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
                    if not OPENROUTER_API_KEY:
                        raise ValueError("OPENROUTER_API_KEY environment variable must be set.")

                    SITE_URL = os.environ.get("SITE_URL", "https://example.com")
                    SITE_NAME = os.environ.get("SITE_NAME", "Music Organizer")
                    OR_MODEL = os.environ.get("OR_MODEL")
                    client = OpenAI(
                        base_url="https://openrouter.ai/api/v1",
                        api_key=OPENROUTER_API_KEY,
                    )

                    # Extract song name and artist from file_path
                    filename = os.path.basename(file_path)
                    parts = filename.split(" - ")
                    if len(parts) > 1:
                        song_name = parts[0].strip()
                        artist = parts[1].replace(".mp3", "").strip()
                    else:
                        song_name = filename.replace(".mp3", "").strip()
                        artist = "unknown"

                        prompt = f"Give the genre of this song ({song_name} by {artist}). Just output the genre, to your best current knowledge. This is the list of allowed genres, so please try to fit the song in one of these: Ambient, Childrens music, Dance, Electronic, Hard rock, House, Italian pop, Italian punk, Italian Rock, Metal, Other, Pop, Punk, Rock, Unknown. If unknown, just output \"unknown\""
                    response = client.chat.completions.create(
                        extra_headers={
                            "HTTP-Referer": SITE_URL,
                            "X-Title": SITE_NAME,
                        },
                        model=OR_MODEL,
                        messages=[
                            {"role": "user", "content": prompt}
                        ]
                    )

                    genre = response.choices[0].message.content.strip()
                    if genre not in ALLOWED_GENRES:
                        print('new genre')
                    return genre  # Return if successful
                except Exception as inner_e:
                    print(f"Retry failed: {inner_e}")
                print("Max retries reached. Returning unknown.")
                return "unknown"
            else:
                print(f"Error calling OpenRouter API: {e}")
            return "unknown"


def read_music_files(music_dir):
    music_files = []
    try:
        for filename in os.listdir(music_dir):
            if filename.endswith(".mp3"):
                path = os.path.join(music_dir, filename)
                music_files.append({"filename": filename, "path": path})
    except Exception as e:
        print(f"Error reading music files: {e}")
        return []  # Return an empty list in case of an error
    return music_files


def write_music_data_to_csv(csv_file, music_data, append=False):
    mode = 'a' if append else 'w'
    try:
        with open(csv_file, mode, newline='') as csvfile:
            csvwriter = csv.writer(csvfile)
            if not append:
                csvwriter.writerow(['filename', 'path', 'genre'])  # Only write header if not appending
            for music_file in music_data:
                row = [
                    f'"{music_file["filename"]}"',
                    f'"{music_file["path"]}"',
                    f'"{music_file["genre"]}"'
                ]
                csvwriter.writerow(row)
    except Exception as e:
        print(f"Error writing to CSV file: {e}")


MUSIC_DIR = os.environ.get("MUSIC_DIR", os.path.expanduser("~/Music"))
CSV_FILE = os.environ.get(
    "MUSIC_CSV_FILE",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "all-music-new.csv"),
)


def main():
    if not os.path.isfile(CSV_FILE):
        write_music_data_to_csv(CSV_FILE, [])

    processed_files = set()
    if os.path.isfile(CSV_FILE):
        with open(CSV_FILE, newline='') as csvfile:
            csvreader = csv.reader(csvfile)
            next(csvreader)  # skip header
            for row in csvreader:
                # Remove double quotes from the path before adding it to the set
                processed_files.add(row[1].strip('"'))  # Add the 'path' field to processed_files set

    music_files = read_music_files(MUSIC_DIR)
    music_data = []

    for music_file in music_files:
        if music_file["filename"] in processed_files:
            continue
        genre = get_genre(music_file["filename"])
        genre = genre.strip()
        music_data.append({"filename": music_file["filename"], "path": music_file["path"], "genre": genre})

        # Regularly update the CSV to avoid data loss
        if len(music_data) % 10 == 0: # process in batches of 10
            write_music_data_to_csv(CSV_FILE, music_data, append=True)
            music_data = []

    # Ensure final data is written
    if music_data:
        write_music_data_to_csv(CSV_FILE, music_data, append=True)

# Call the main function
if __name__ == "__main__":
    main()
