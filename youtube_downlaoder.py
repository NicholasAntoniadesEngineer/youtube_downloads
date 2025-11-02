import os
import subprocess
import csv
import sys

# Constants
CSV_FILENAME = 'videos_and_categories.csv'
DOWNLOAD_DIRECTORY_NAME = 'youtube_downloads'
VIDEO_FORMAT_SPECIFIER = 'bestvideo[height<=1080]+bestaudio/best[height<=1080]'
OUTPUT_TEMPLATE = '%(title)s.%(ext)s'


def load_categories_from_csv(csv_file_path):
    """
    Load categories and URLs from a CSV file.
    
    Args:
        csv_file_path: Path to the CSV file with format: category,url
        
    Returns:
        Dictionary mapping category names to lists of URLs: {category: [url1, url2, ...]}
        
    Raises:
        SystemExit: If file not found, read error, or no categories found
    """
    categories_dict = {}
    
    try:
        with open(csv_file_path, 'r', encoding='utf-8') as csv_file:
            reader = csv.DictReader(csv_file)
            for row in reader:
                category_name = row['category'].strip()
                video_url = row['url'].strip()
                
                if category_name and video_url:
                    if category_name not in categories_dict:
                        categories_dict[category_name] = []
                    categories_dict[category_name].append(video_url)
                    
    except FileNotFoundError:
        print(f"ERROR: CSV file not found: {csv_file_path}")
        sys.exit(1)
    except Exception as error:
        print(f"ERROR: Failed to read CSV file: {error}")
        sys.exit(1)
    
    if not categories_dict:
        print("ERROR: No categories found in CSV file")
        sys.exit(1)
    
    return categories_dict


def verify_yt_dlp_installation():
    """
    Verify that yt-dlp is installed and accessible.
    
    Raises:
        SystemExit: If yt-dlp is not installed or not in PATH
    """
    try:
        version_result = subprocess.run(
            ['yt-dlp', '--version'],
            capture_output=True,
            text=True,
            check=False
        )
        
        if version_result.returncode != 0:
            print("ERROR: yt-dlp is not installed or not in PATH")
            print("Install it with: pip install yt-dlp")
            sys.exit(1)
            
        print(f"Using yt-dlp version: {version_result.stdout.strip()}")
        
    except FileNotFoundError:
        print("ERROR: yt-dlp is not installed or not in PATH")
        print("Install it with: pip install yt-dlp")
        sys.exit(1)


def build_download_command(video_url, output_directory):
    """
    Build the yt-dlp command for downloading a video.
    
    Args:
        video_url: URL of the video to download
        output_directory: Directory where the video will be saved
        
    Returns:
        List of command arguments for subprocess.run
    """
    output_path = os.path.join(output_directory, OUTPUT_TEMPLATE)
    
    return [
        'yt-dlp',
        '-f', VIDEO_FORMAT_SPECIFIER,
        '--merge-output-format', 'mp4',
        '--no-playlist',
        '--newline',
        '-o', output_path,
        video_url
    ]


def handle_download_success(result_output):
    """
    Print relevant information from successful download output.
    
    Args:
        result_output: Standard output from yt-dlp command
    """
    if not result_output:
        return
    
    output_lines = result_output.strip().split('\n')
    relevant_keywords = ['Destination:', '.mp4', 'has already been downloaded']
    
    for line in output_lines:
        if any(keyword in line for keyword in relevant_keywords):
            print(f"    {line}")


def handle_download_error(video_url, result):
    """
    Print error information from a failed download attempt.
    
    Args:
        video_url: URL that failed to download
        result: CompletedProcess object from subprocess.run
    """
    print(f"    ERROR: Download failed for {video_url}")
    print(f"    Return code: {result.returncode}")
    
    if result.stderr:
        print(f"    Error details:\n{result.stderr}")
    if result.stdout:
        print(f"    Output:\n{result.stdout}")


def download_video(video_url, output_directory, current_index, total_count):
    """
    Download a single video using yt-dlp.
    
    Args:
        video_url: URL of the video to download
        output_directory: Directory where the video will be saved
        current_index: Current video number (for progress display)
        total_count: Total number of videos in the category
    """
    print(f"  [{current_index}/{total_count}] Downloading: {video_url}")
    
    try:
        download_command = build_download_command(video_url, output_directory)
        
        download_result = subprocess.run(
            download_command,
            capture_output=True,
            text=True,
            check=False
        )
        
        if download_result.returncode != 0:
            handle_download_error(video_url, download_result)
        else:
            print(f"    ✓ Successfully downloaded")
            handle_download_success(download_result.stdout)
            
    except Exception as error:
        print(f"    ERROR downloading {video_url}: {error}")
        if hasattr(error, 'stderr') and error.stderr:
            print(f"    Details: {error.stderr}")
        if hasattr(error, 'stdout') and error.stdout:
            print(f"    Output: {error.stdout}")


def download_category_videos(category_name, video_urls, base_download_directory):
    """
    Download all videos for a given category.
    
    Args:
        category_name: Name of the category
        video_urls: List of video URLs to download
        base_download_directory: Base directory where category folders will be created
    """
    category_directory = os.path.join(base_download_directory, category_name)
    os.makedirs(category_directory, exist_ok=True)
    
    print(f"\nProcessing category: {category_name} ({len(video_urls)} videos)")
    
    for video_index, video_url in enumerate(video_urls, start=1):
        download_video(
            video_url,
            category_directory,
            video_index,
            len(video_urls)
        )


def main():
    """Main execution function for the YouTube video downloader."""
    print("Starting YouTube video downloader...")
    
    script_directory = os.path.dirname(os.path.abspath(__file__))
    csv_file_path = os.path.join(script_directory, CSV_FILENAME)
    
    print(f"Loading categories from: {csv_file_path}")
    categories_dict = load_categories_from_csv(csv_file_path)
    
    total_video_count = sum(len(urls) for urls in categories_dict.values())
    print(f"Loaded {len(categories_dict)} categories with {total_video_count} total videos")
    
    verify_yt_dlp_installation()
    
    download_base_directory = os.path.join(script_directory, DOWNLOAD_DIRECTORY_NAME)
    os.makedirs(download_base_directory, exist_ok=True)
    print(f"Download directory: {download_base_directory}")

    for category_name, video_urls in categories_dict.items():
        download_category_videos(category_name, video_urls, download_base_directory)

    print("Download process completed.")


if __name__ == "__main__":
    main()