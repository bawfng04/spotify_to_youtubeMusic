# Spotify to YouTube Music Importer

A Python tool that automatically imports Spotify playlists (in CSV format) to YouTube Music. Unlike standard importers that often pick random music videos or covers, this tool uses a "Smart Matching" algorithm to ensure it finds the correct official audio tracks.

## How It Works (The Logic)

This script goes beyond simple keyword searching. For every song in your CSV:

1. **Deep Search:** Instead of taking the first result, it fetches the top 10 search results from YouTube Music with a strict `filter="songs"` parameter.
2. **Text Cleaning:** It normalizes titles by removing noise words like "(Official Audio)", "(Video)", or "(feat. XYZ)" to ensure fair comparison.
3. **Smart Scoring:** It uses the `difflib` library to calculate similarity scores:
   - **Title Match:** 70% weight.
   - **Artist Match:** 30% weight.
4. **Best Match Selection:** It compares all candidates and selects the one with the highest combined score. This effectively filters out Remixes, Covers, or Live versions that might appear at the top of search results, ensuring your playlist contains the original studio versions.

## Prerequisites

- Python 3.x
- Required libraries:

  pip install ytmusicapi pandas

## Setup

### 1. Authentication (browser.json)

To give the script access to your YouTube Music account:

1. Open your terminal in the project folder.
2. Run: `ytmusicapi browser`
3. Follow the instructions: Copy the Request Headers from your browser's Network tab (F12) when visiting music.youtube.com and paste them into the terminal.
4. This will generate a `browser.json` file.

### 2. Prepare Data

1. Create a folder named `spotify_albums` in the project root.
2. Export your Spotify playlists to CSV files (tools like Exportify are recommended).
3. Place your `.csv` files inside the `spotify_albums` folder.

**Note:** The CSV files must contain columns named "Track Name" and "Artist Name(s)".

## Usage

Run the batch importer script:

python import_batch.py

The script will:

- Iterate through all CSV files in the folder.
- Create a corresponding playlist on YouTube Music for each file.
- Scan, match, and add songs to the playlists.
- Log any missing tracks to `import_errors.txt` for manual review.

## Security Warning

- **Never** upload your `browser.json` file to GitHub or share it publicly. It contains your session cookies.
- A `.gitignore` file is included in this repository to prevent accidental commits of sensitive files.
