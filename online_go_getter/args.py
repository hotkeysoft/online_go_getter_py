#!/usr/bin/env python3
import argparse
import logging
import os
from posixpath import normpath
log = logging.getLogger(__name__)

def valid_file(param):
    _, ext = os.path.splitext(param)
    if ext.lower() not in ('.sfv'):
        raise argparse.ArgumentTypeError('File must have a sfv extension')
    return param

def parse_args(args=None):
    parser = argparse.ArgumentParser(
        description='Retrieves game information from online-go.com.',
        fromfile_prefix_chars='@'
    )

    parser.add_argument(
        '-b', '--base-url',
        help="base url (default: https://online-go.com)",
        type=str,
        metavar='baseurl',
        dest='baseUrl',
        default='https://online-go.com'
    )

    parser.add_argument(
        '-u', '--user',
        help="user id",
        type=int,
        metavar='userid',
        dest='userId',
        default=1913481,
        #required=True
    )

    parser.add_argument(
        '--download',
        metavar='FORMAT',
        help='download individual game files. Formats: sgf (default), json',
        nargs='*',
        choices=['sgf', 'json'],
        default=None
    )

    parser.add_argument(
        '-o', '--output-directory',
        help="output directory for downloaded files",
        metavar='outputdir',
        dest='outputDir',
        default='.'
    )

    parser.add_argument(
        '--version',
        help="print version info",
        action="store_true"
    )

    parser.add_argument(
        '--debug',
        help="print debugging statements",
        action="store_const", dest="loglevel", const=logging.DEBUG,
        default=logging.INFO,
    )

    return parser.parse_args(args)
