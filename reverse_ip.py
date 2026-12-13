#!/usr/bin/env python3
"""
reverse_ip.py - Reverse IP lookup tool (standard library only).

For each IP address (or hostname, which is resolved first) it reports:
  1. PTR records           - the reverse DNS names for the IP
  2. Forward-confirmed     - which PTR names resolve back to the same IP
  3. TLS certificate names - hostnames in the cert served on port 443 (optional)
  4. Hosted domains        - other domains sharing the IP, via the HackerTarget
                             public API (optional; free tier is rate-limited)
  5. Geolocation           - city, region, country, coordinates, timezone and
                             network owner via ipinfo.io (optional, --geo)

Accepts IPs, domains, or full links (the domain is extracted from the URL).
Run with no arguments to be prompted to paste a link or IP.

Examples:
  python reverse_ip.py
  python reverse_ip.py "https://www.example.com/some/page?id=1"
  python reverse_ip.py 8.8.8.8
  python reverse_ip.py example.com 1.1.1.1 --tls
  python reverse_ip.py -f ips.txt --json > results.json
  cat ips.txt | python reverse_ip.py --no-web
"""
import argparse
import ipaddress
import json
import socket
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request

HOSTED_API = "https://api.hackertarget.com/reverseiplookup/?q={}"
GEO_API = "https://ipinfo.io/{}/json"
USER_AGENT = "reverse-ip-tool/1.0"


def normalize(addr):
    return str(ipaddress.ip_address(addr.split("%")[0]))


def extract_host(target):
    """Pull the hostname out of a link (https://site.com/path?x=1 -> site.com).
    Plain IPs and bare domains pass through unchanged."""
    t = target.strip().strip("<>\"'")
    try:
        ipaddress.ip_address(t.split("%")[0])
        return t
    except ValueError:
        pass
    try:
        parsed = urllib.parse.urlsplit(t if "://" in t else "//" + t)
        return parsed.hostname or t
    except ValueError:
        return t


def resolve_target(target):
    """Return (host, ip) for a link, hostname, or IP input."""
    host = extract_host(target)
    try:
        return host, normalize(host)
    except ValueError:
        pass
    infos = socket.getaddrinfo(host, None)
    return host, normalize(infos[0][4][0])


def ptr_lookup(ip):
    try:
        name, aliases, _ = socket.gethostbyaddr(ip)
        return [name] + list(aliases)
    except OSError:
        return []


def forward_confirmed(ip, names):
    confirmed = []
    for name in names:
        try:
            addrs = {normalize(i[4][0]) for i in socket.getaddrinfo(name, None)}
        except OSError:
            continue
        if ip in addrs:
            confirmed.append(name)
    return confirmed


def tls_names(ip, port=443, timeout=5.0):
    """Names from the certificate's subject / SAN. Only works for certs that
    chain to a trusted CA (self-signed certs return an empty list)."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False  # we connect by IP, so hostname won't match
    try:
        with socket.create_connection((ip, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock) as tls:
                cert = tls.getpeercert()
    except (OSError, ssl.SSLError):
        return []
    names = [v for k, v in cert.get("subjectAltName", ()) if k == "DNS"]
    for rdn in cert.get("subject", ()):
        for k, v in rdn:
            if k == "commonName" and v not in names:
                names.append(v)
    return names


def hosted_domains(ip, timeout=10.0):
    """Domains co-hosted on this IP. Returns (domains, error_message)."""
    url = HOSTED_API.format(urllib.parse.quote(ip))
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", "replace").strip()
    except (urllib.error.URLError, OSError) as exc:
        return [], f"request failed: {exc}"
    low = body.lower()
    if not body or low.startswith("error") or "api count exceeded" in low:
        return [], body or "empty response"
    if "no dns a records" in low:
        return [], None
    return sorted({line.strip() for line in body.splitlines() if line.strip()}), None


def geo_lookup(ip, timeout=10.0):
    """IP geolocation via ipinfo.io (free tier, no key, rate-limited).
    Returns (info_dict, error_message). Accuracy is typically city-level at best."""
    url = GEO_API.format(urllib.parse.quote(ip))
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        return {}, "rate limit reached" if exc.code == 429 else f"HTTP {exc.code}"
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return {}, f"request failed: {exc}"
    if data.get("bogon"):
        return {}, "reserved/bogon address"
    lat, _, lon = (data.get("loc") or "").partition(",")
    info = {
        "city": data.get("city"),
        "region": data.get("region"),
        "country": data.get("country"),
        "postal": data.get("postal"),
        "latitude": float(lat) if lat else None,
        "longitude": float(lon) if lon else None,
        "timezone": data.get("timezone"),
        "org": data.get("org"),  # ASN + network owner
    }
    return {k: v for k, v in info.items() if v not in (None, "")}, None


def lookup(target, args):
    result = {"input": target}
    try:
        host, ip = resolve_target(target)
    except (OSError, ValueError) as exc:
        result["error"] = f"could not resolve: {exc}"
        return result

    if host != target.strip():
        result["host"] = host
    result["ip"] = ip
    ptr = ptr_lookup(ip)
    result["ptr"] = ptr
    result["forward_confirmed"] = forward_confirmed(ip, ptr)

    if args.tls:
        result["tls_names"] = tls_names(ip, timeout=args.timeout)

    if args.geo:
        if not ipaddress.ip_address(ip).is_global:
            result["geo"] = {}
            result["geo_note"] = "skipped: not a public IP"
        else:
            info, err = geo_lookup(ip, timeout=args.timeout)
            result["geo"] = info
            if err:
                result["geo_note"] = err

    if not args.no_web:
        if not ipaddress.ip_address(ip).is_global:
            result["hosted_domains"] = []
            result["hosted_note"] = "skipped: not a public IP"
        else:
            domains, err = hosted_domains(ip, timeout=args.timeout)
            result["hosted_domains"] = domains
            if err:
                result["hosted_note"] = err
    return result


def print_result(r):
    print(f"=== {r['input']}" + (f"  ->  {r['ip']}" if "ip" in r and r["ip"] != r["input"] else ""))
    if "error" in r:
        print(f"  error: {r['error']}\n")
        return
    if "host" in r and r["host"] != r["ip"]:
        print(f"  Host: {r['host']}")

    def section(title, items, note=None):
        print(f"  {title}:")
        if items:
            for item in items:
                print(f"    - {item}")
        else:
            print(f"    (none){'  ' + note if note else ''}")

    section("PTR records", r["ptr"])
    section("Forward-confirmed", r["forward_confirmed"])
    if "geo" in r:
        print("  Geolocation:")
        if r["geo"]:
            for k, v in r["geo"].items():
                print(f"    {k:<10} {v}")
        else:
            print(f"    (none)  {r.get('geo_note', '')}")
    if "tls_names" in r:
        section("TLS certificate names", r["tls_names"])
    if "hosted_domains" in r:
        n = len(r["hosted_domains"])
        section(f"Hosted domains ({n})", r["hosted_domains"], r.get("hosted_note"))
    print()


def collect_targets(args):
    targets = list(args.targets)
    if args.file:
        with open(args.file, encoding="utf-8") as fh:
            targets += [l.strip() for l in fh if l.strip() and not l.startswith("#")]
    if not targets and not sys.stdin.isatty():
        targets += [l.strip() for l in sys.stdin if l.strip() and not l.startswith("#")]
    elif not targets:
        try:
            answer = input("Paste a link, domain, or IP address (separate several with spaces): ")
        except (EOFError, KeyboardInterrupt):
            return []
        targets += answer.replace(",", " ").split()
    return targets


def main():
    p = argparse.ArgumentParser(description="Reverse IP lookup tool")
    p.add_argument("targets", nargs="*", help="IP addresses or hostnames")
    p.add_argument("-f", "--file", help="file with one target per line")
    p.add_argument("--json", action="store_true", help="output JSON")
    p.add_argument("--tls", action="store_true", help="also read names from the port-443 TLS certificate")
    p.add_argument("--geo", action="store_true", help="also look up IP geolocation (city, country, coordinates, ASN/org)")
    p.add_argument("--no-web", action="store_true", help="skip the third-party hosted-domains lookup")
    p.add_argument("--timeout", type=float, default=8.0, help="network timeout in seconds (default 8)")
    args = p.parse_args()

    targets = collect_targets(args)
    if not targets:
        p.print_help()
        return 1

    results = [lookup(t, args) for t in targets]
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            print_result(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())