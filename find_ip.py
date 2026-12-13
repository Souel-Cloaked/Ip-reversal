#!/usr/bin/env python3
"""
find_ip.py - IP address finder (standard library only).

  python find_ip.py                    show your local and public IP addresses
  python find_ip.py google.com         find the IP addresses of a domain
  python find_ip.py google.com bbc.co.uk --json
  python find_ip.py -f domains.txt     look up many domains (one per line)
"""
import argparse
import json
import socket
import sys
import urllib.error
import urllib.request

PUBLIC_IP_APIS = ["https://api.ipify.org", "https://icanhazip.com"]


def local_ip(family=socket.AF_INET):
    """The IP your machine uses for outbound traffic (no data is actually sent)."""
    target = ("8.8.8.8", 80) if family == socket.AF_INET else ("2001:4860:4860::8888", 80)
    try:
        with socket.socket(family, socket.SOCK_DGRAM) as s:
            s.connect(target)
            return s.getsockname()[0]
    except OSError:
        return None


def public_ip(timeout=6.0):
    """Your internet-facing IP, as seen by an external service."""
    for url in PUBLIC_IP_APIS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "find-ip-tool/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                ip = resp.read().decode().strip()
            socket.inet_pton(socket.AF_INET6 if ":" in ip else socket.AF_INET, ip)  # sanity check
            return ip
        except (urllib.error.URLError, OSError, ValueError):
            continue
    return None


def find_domain_ips(domain):
    """Resolve a domain to its IPv4 and IPv6 addresses."""
    domain = domain.strip().lower()
    for prefix in ("https://", "http://"):
        if domain.startswith(prefix):
            domain = domain[len(prefix):]
    domain = domain.split("/")[0]
    result = {"domain": domain, "ipv4": [], "ipv6": []}
    try:
        infos = socket.getaddrinfo(domain, None, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        result["error"] = f"could not resolve ({exc.strerror or exc})"
        return result
    for family, _, _, _, sockaddr in infos:
        key = "ipv4" if family == socket.AF_INET else "ipv6"
        addr = sockaddr[0].split("%")[0]
        if addr not in result[key]:
            result[key].append(addr)
    return result


def show_my_ips(as_json, timeout):
    info = {
        "hostname": socket.gethostname(),
        "local_ipv4": local_ip(socket.AF_INET),
        "local_ipv6": local_ip(socket.AF_INET6),
        "public_ip": public_ip(timeout),
    }
    if as_json:
        print(json.dumps(info, indent=2))
        return
    print(f"Hostname:     {info['hostname']}")
    print(f"Local IPv4:   {info['local_ipv4'] or 'not found'}")
    print(f"Local IPv6:   {info['local_ipv6'] or 'not found'}")
    print(f"Public IP:    {info['public_ip'] or 'unavailable (no internet?)'}")


def main():
    p = argparse.ArgumentParser(description="IP address finder")
    p.add_argument("domains", nargs="*", help="domains to look up (omit to show your own IPs)")
    p.add_argument("-f", "--file", help="file with one domain per line")
    p.add_argument("--json", action="store_true", help="output JSON")
    p.add_argument("--timeout", type=float, default=6.0, help="timeout for the public-IP lookup")
    args = p.parse_args()

    domains = list(args.domains)
    if args.file:
        with open(args.file, encoding="utf-8") as fh:
            domains += [l.strip() for l in fh if l.strip() and not l.startswith("#")]

    if not domains:
        show_my_ips(args.json, args.timeout)
        return 0

    results = [find_domain_ips(d) for d in domains]
    if args.json:
        print(json.dumps(results, indent=2))
        return 0
    for r in results:
        print(f"=== {r['domain']}")
        if "error" in r:
            print(f"  error: {r['error']}\n")
            continue
        for label, key in (("IPv4", "ipv4"), ("IPv6", "ipv6")):
            for addr in r[key]:
                print(f"  {label}: {addr}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
