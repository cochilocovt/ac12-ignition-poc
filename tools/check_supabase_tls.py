"""Check a Supabase Session pooler TLS endpoint without database credentials."""

import argparse
import json
import socket
import ssl
import struct
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True)
    parser.add_argument("--ca", type=Path, required=True)
    args = parser.parse_args()
    if not args.host.endswith(".pooler.supabase.com") or "/" in args.host:
        parser.error("Only a Supabase shared pooler hostname is allowed")

    context = ssl.create_default_context(cafile=str(args.ca))
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    with socket.create_connection((args.host, 5432), timeout=10) as transport:
        transport.sendall(struct.pack("!II", 8, 80877103))
        if transport.recv(1) != b"S":
            raise RuntimeError("Session pooler rejected PostgreSQL TLS negotiation")
        with context.wrap_socket(transport, server_hostname=args.host) as secure:
            certificate = secure.getpeercert()
            result = {
                "host": args.host,
                "port": 5432,
                "tls_version": secure.version(),
                "cipher": secure.cipher()[0],
                "certificate_chain_verified": True,
                "hostname_verified": context.check_hostname,
                "ca_file": str(args.ca),
                "certificate_expires": certificate.get("notAfter"),
                "database_authentication": "not attempted; human password entry pending",
            }
            print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
