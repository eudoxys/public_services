"""Command line interface

See `public_services` for the command syntax.

Examples
--------

    public_services annual -S CA -C Alameda

prints the annual energy (GWh/yr) of every category in Alameda County, and

    public_services print -S CA -C Alameda -Y 2020 -g -s -o alameda.csv

writes the hourly 2020 load (MW) of every category, with service-group and
`loads`-sector columns, to `alameda.csv`.
"""

import sys
import argparse
import logging
import warnings

import pandas as pd

from public_services.annual import Annual
from public_services.categories import CATEGORIES, PUBLIC, RETAIL, WHOLESALE
from public_services.public import PublicServices

_logger = logging.getLogger(__file__)

GROUPNAMES = {"public":PUBLIC,"retail":RETAIL,"wholesale":WHOLESALE,"all":list(CATEGORIES)}
"""Group names accepted by `-c|--categories`"""

def _categories(text:str|None) -> list[str]|None:
    """@private Expand a comma-separated list of categories and group names"""
    if text is None:
        return None
    result = []
    for item in text.split(","):
        item = item.strip()
        for category in GROUPNAMES.get(item,[item]):
            if category not in result:
                result.append(category)
    return result

def main(argv:list[str]|None=None) -> int:
    """Command line entry point

    Arguments
    ---------

      - `argv`: command line arguments (default `sys.argv[1:]`)

    Returns
    -------

      - `int`: exit code (0 on success)
    """
    parser = argparse.ArgumentParser(prog="public_services",
        epilog="See https://www.eudoxys.com/public_services for full documentation.")
    parser.add_argument("command",choices=["annual","print"],
        help="`annual` prints annual GWh by county and category; `print` prints the hourly 2018 load (MW) of one county")
    parser.add_argument("--version",action="version",version=f"%(prog)s {sys.modules[__package__].__version__}")
    parser.add_argument("-S","--state",help="two-letter state code")
    parser.add_argument("-C","--county",help="county name (as fips.Counties spells it) or 5-digit FIPS code")
    parser.add_argument("-c","--categories",
        help="comma-separated categories or lists (public, retail, wholesale, all); default public")
    parser.add_argument("-Y","--year",type=int,default=2018,help="calendar year of the hourly index (print only; default 2018)")
    parser.add_argument("-g","--groups",action="store_true",help="add PublicServices.GROUPS columns (print only)")
    parser.add_argument("-s","--sectors",action="store_true",help="add PublicServices.SECTORS columns (print only)")
    parser.add_argument("-o","--output",help="write CSV to this file instead of printing")
    parser.add_argument("-d","--debug",action="store_true",help="enable debug logging and traceback on exceptions")
    parser.add_argument("-w","--warning",action="store_true",help="enable warning messages from python")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.debug else logging.WARNING)
    if not args.warning:
        warnings.simplefilter("ignore")

    try:
        categories = _categories(args.categories)
        if args.command == "annual":
            data = Annual(args.state,args.county)
            if categories is not None:
                unknown = [x for x in categories if x not in CATEGORIES]
                if unknown:
                    raise ValueError(f"unknown categories {unknown}")
                data = data[["ST","county"] + [f"{x}_GWh" for x in categories]]
        else:
            if args.state is None or args.county is None:
                raise ValueError("print requires --state and --county")
            collect = {}
            if args.groups:
                collect.update(PublicServices.GROUPS)
            if args.sectors:
                collect.update(PublicServices.SECTORS)
            data = PublicServices(args.state,args.county,args.year,categories=categories,
                collect=collect or None)
        if args.output:
            data.to_csv(args.output)
        else:
            with pd.option_context("display.max_rows",None if args.command == "annual" else 10,
                    "display.width",None,"display.max_columns",None):
                print(data)
        return 0
    except Exception as err: # pylint: disable=broad-exception-caught
        if args.debug:
            raise
        print(f"ERROR [public_services]: {err}",file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
