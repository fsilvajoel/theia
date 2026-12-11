import argparse


def main() -> None:
    parser = argparse.ArgumentParser(prog="tehia")
    sub = parser.add_subparsers(dest="comando")

    config_set = sub.add_parser("config")
    config_set.add_argument("acao", choices=["set"])
    config_set.add_argument("chave")
    config_set.add_argument("valor")

    args = parser.parse_args()

    if args.comando == "config" and args.acao == "set":
        pass


if __name__ == "__main__":
    main()
