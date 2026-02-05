import os
import time
import pandas as pd
from ytmusicapi import YTMusic
from difflib import SequenceMatcher

THRESHOLD_TITLE = 0.6
THRESHOLD_ARTIST = 0.4
MAX_RESULTS = 10  # Tăng số kết quả search để có nhiều lựa chọn hơn


def similarity(a, b):
    return SequenceMatcher(None, str(a).lower(), str(b).lower()).ratio()


def clean_text(text):
    return (
        str(text)
        .lower()
        .replace("(official audio)", "")
        .replace("(official video)", "")
        .replace("(official music video)", "")
        .strip()
    )


if not os.path.exists("browser.json"):
    print("Browser.json not found. Run 'ytmusicapi browser' first.")
    exit()

yt = YTMusic("browser.json")
folder_path = "spotify_albums"

if not os.path.exists(folder_path):
    print(f"Folder '{folder_path}' not found.")
    exit()

files = [f for f in os.listdir(folder_path) if f.endswith(".csv")]
if not files:
    print(f"No CSV files in '{folder_path}'.")
    exit()

print(f"Found {len(files)} playlists. Starting import...\n" + "=" * 50)

for i, filename in enumerate(files):
    file_path = os.path.join(folder_path, filename)
    playlist_name = filename.replace(".csv", "").replace("_", " ")

    print(f"\n[{i+1}/{len(files)}] Processing: {playlist_name}")

    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        print(f"CSV read error: {e}. Skipping.")
        continue

    try:
        desc = f"Imported from Spotify: {playlist_name}"
        playlist_id = yt.create_playlist(playlist_name, desc)
        print(f"   Created playlist ID: {playlist_id}")
    except Exception as e:
        print(f"Playlist creation error: {e}. Skipping.")
        continue

    video_ids = []
    not_found_log = []

    print(f"   Searching {len(df)} songs...")

    for index, row in df.iterrows():
        try:
            s_name = str(row.get("Track Name", row.get("Name", "")))
            s_artist = str(row.get("Artist Name(s)", row.get("Artist", "")))

            if not s_name or not s_artist:
                continue

            query = f"{s_name} {s_artist}"
            search_results = yt.search(query, filter="songs", limit=MAX_RESULTS)

            best_match_id = None
            best_score = 0

            if search_results:
                for result in search_results:
                    if result.get("resultType") != "song":
                        continue

                    ytm_artists = " ".join(
                        [a["name"] for a in result.get("artists", [])]
                    )
                    artist_score = similarity(s_artist, ytm_artists)

                    ytm_title = clean_text(result.get("title"))
                    csv_title = clean_text(s_name)
                    title_score = similarity(csv_title, ytm_title)

                    combined_score = (title_score * 0.7) + (artist_score * 0.3)

                    if (
                        title_score >= THRESHOLD_TITLE
                        and artist_score >= THRESHOLD_ARTIST
                    ):
                        if combined_score > best_score:
                            best_score = combined_score
                            best_match_id = result["videoId"]

            if best_match_id:
                video_ids.append(best_match_id)
            else:
                print(f"      Not found: {s_name} - {s_artist}")
                not_found_log.append(f"{s_name} - {s_artist}")

        except Exception as e:
            print(f"      Error: {e}")
            time.sleep(1)

    if video_ids:
        print(f"   Adding {len(video_ids)} songs...")
        chunk_size = 50
        for k in range(0, len(video_ids), chunk_size):
            chunk = video_ids[k : k + chunk_size]
            try:
                yt.add_playlist_items(playlist_id, chunk)
            except Exception as e:
                print(f"      Add error: {e}")
                time.sleep(2)
        print(f"   Success: {len(video_ids)}/{len(df)}")
    else:
        print("   No songs added.")

    if not_found_log:
        with open("import_errors.txt", "a", encoding="utf-8") as f:
            f.write(f"\n--- {playlist_name} ---\n")
            for item in not_found_log:
                f.write(f"{item}\n")
        print(f"   Logged {len(not_found_log)} errors to 'import_errors.txt'")

    time.sleep(3)

print("\n" + "=" * 50 + "\nImport completed.")
