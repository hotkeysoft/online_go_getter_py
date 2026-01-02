#!/usr/bin/env python3
import requests
import time
import os
import logging
import sys
import json
from os import path
from .args import parse_args
from ._version import print_version_info

log = logging.getLogger()

class LogFormatter(logging.Formatter):
    def format(self, record):
        if record.levelno == logging.INFO:
            self._style._fmt = "%(message)s"
        else:
            self._style._fmt = "%(levelname)s: %(message)s"
        return super().format(record)


def make_path(baseDir, fileName):
    return path.join(baseDir, fileName)

game_urls = {}

def retrieve_game_list(url, gameListFile):
    game_urls.clear()
    firstPage = True

    try:
        outputFile = None
        if gameListFile: 
           log.info(f"Saving game data to {gameListFile}")
           outputFile = open(gameListFile, "w", encoding="utf-8")
           outputFile.write("[")

        while url:
            log.debug(f"Getting data from {url}")
            response = requests.get(url)
            data = response.json()
            if firstPage and "count" in data:
                log.info(f"Total games: {data['count']}")

            results = data.get("results", [])
            log.debug(f'found {len(results)} games')

            if outputFile: 
                for i, item in enumerate(results):
                    if not firstPage or i > 0:
                        outputFile.write(",\n")
                    json.dump(item, outputFile, ensure_ascii=False)                   

            for result in data["results"]:
                if "related" in result and "detail" in result["related"]:
                    game_details_url = result["related"]["detail"]
                    game_id = game_details_url.split("/")[-1]
                    game_urls[game_id] = game_details_url

            # Check if there's a next page
            url = data.get("next")
            firstPage = False
            log.debug(f'Next page: {url}')

        if outputFile:            
            outputFile.write("]")
    except Exception as e:
        log.error(f"Error: {e}")
    finally:
        if outputFile:
            outputFile.close()

def download_games_json(args):
    log.info(f"Downloading {len(game_urls)} game files in JSON format")
    for gameId, gameUrl in game_urls.items():
        outputFile = make_path(args.outputDir, f"game_{gameId}.json")
        download_file(f"{args.baseUrl}/{gameUrl}", outputFile)


def download_games_sgf(args):
    log.info(f"Downloading {len(game_urls)} game files in SGF format")
    for gameId, gameUrl in game_urls.items():
        outputFile = make_path(args.outputDir, f"game_{gameId}.sgf")
        download_file(f"{args.baseUrl}/{gameUrl}/sgf", outputFile)


def download_file(url, filename, retries=5, base_delay=30):
    if os.path.exists(filename):
        log.info(f"{filename} already exists, skipping download")
        return
    
    log.info(f'Downloading {filename} from {url}')

    for attempt in range(retries):
        try:
            response = requests.get(url)

            if response.status_code == 200:
                with open(filename, "wb") as file:
                    file.write(response.content)
                return
            elif response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", base_delay))
                log.warning(f"Rate limited, waiting {retry_after}s...")
                time.sleep(retry_after)
        except requests.RequestException as e:
            log.error(f"Error: {e}")

    log.error(f"Giving up on {filename}")


def main(argv):
    args = parse_args(argv[1:])

    if args.version:
        print_version_info()
        return

    # Normalization: if --download is provided but no formats given, default to ['sgf']
    if args.download is not None and not args.download:
        args.download = ['sgf']

    # Configure logging
    old_loglevel = log.level
    handler = logging.StreamHandler()
    handler.setFormatter(LogFormatter())
    log.setLevel(args.loglevel)
    log.addHandler(handler)

    try:
        userUrl = f"{args.baseUrl}/api/v1/players/{args.userId}"
        params = "page_size=50&page=1&source=play&ended__isnull=false&ordering=-ended"
        gamesUrl = f"{userUrl}/games/?{params}"

        gameListOutputFile = make_path(args.outputDir, f"games_{args.userId}.json")

        retrieve_game_list(gamesUrl, gameListOutputFile)
        log.info(f"Retrieved data for {len(game_urls)} games")

        if args.download:
            log.debug(f"Downloading in formats: {args.download}")
            if 'sgf' in args.download:
                download_games_sgf(args)
            if 'json' in args.download:
                download_games_json(args)

        else:
            log.debug("No download requested")
    finally:
        # Reset log in case we're not running as a standalone app
        log.removeHandler(handler)
        log.setLevel(old_loglevel)


if __name__ == '__main__':
    MIN_PYTHON = (3, 10)
    if sys.version_info < MIN_PYTHON:
        sys.exit("Python %s.%s or later is required.\n" % MIN_PYTHON)
    main(sys.argv)
