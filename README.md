# IP Tools

Two small command-line tools for working with IP addresses. Both use only Python's standard library, so there is nothing to install.

| File | What it does |
|---|---|
| `reverse_ip.py` | Starts from an IP, domain, or link and finds the names, co-hosted domains, and location behind it |
| `find_ip.py` | Finds the IP addresses of a domain, or shows your own local and public IP |

## Requirements

- Python 3.7 or newer. Check with `python --version` (or `python3 --version`).
- An internet connection for the lookups that call outside services (marked below).

## Setup

1. Save `reverse_ip.py` and `find_ip.py` in the same folder, for example your Downloads folder.
2. Open a terminal in that folder. In Windows PowerShell:
   ```
   cd $HOME\Downloads
   ```
3. Run a script (see below). On Windows use `python`, `python3`, or `py`, whichever works on your machine. On macOS and Linux use `python3`.

> If you see `can't open file ... No such file or directory`, your terminal is in the wrong folder. Use `cd` to move to the folder containing the script, or give the full path to the file.

### Running from another drive (Windows)

Python only needs to be installed somewhere on the computer (usually `C:`). The scripts can live on any other drive, such as `L:`, and Python does not need to be installed there.

Put all five files (`reverse_ip.py`, `find_ip.py`, `reverse_ip.bat`, `find_ip.bat`, `README.md`) in one folder on that drive. Then use any of these:

1. **Double-click** `reverse_ip.bat` or `find_ip.bat`. The window stays open so you can read the result.
2. **From PowerShell**, switch drives and run the launcher:
   ```
   L:
   cd L:\your\folder
   .\reverse_ip.bat "https://www.example.com"
   .\find_ip.bat google.com
   ```
3. **From any folder or drive**, give the full path:
   ```
   .\reverse_ip.bat
   L:\your\folder\reverse_ip.bat "https://www.example.com"
   python L:\your\folder\reverse_ip.py "https://www.example.com"
   ```

The `.bat` launchers look for Python (`py`, `python`, then `python3`) and run the script sitting next to them, so they work no matter which folder your terminal is in. If Python isn't found, they tell you where to download it.

---

## reverse_ip.py

Reverse IP lookup. Give it an IP address, a domain, or a full link. If you give it a link, the domain is extracted automatically.

### Usage

```
python reverse_ip.py                                  # prompts you to paste a link or IP
python reverse_ip.py 8.8.8.8
python reverse_ip.py example.com
python reverse_ip.py "https://www.example.com/page?id=1"
python reverse_ip.py 8.8.8.8 --geo --tls
python reverse_ip.py -f targets.txt --json > results.json
```

Put links in quotes in PowerShell, since characters like `&` and `?` can confuse the shell.

### What it reports

- **PTR records** - the reverse DNS names registered for the IP.
- **Forward-confirmed** - the PTR names that also resolve back to the same IP. These are the trustworthy ones.
- **Hosted domains** - other domains on the same IP, from the HackerTarget API. *(online)*
- **Geolocation** (`--geo`) - city, region, country, postal code, coordinates, timezone, and ASN/network owner, from ipinfo.io. *(online)*
- **TLS certificate names** (`--tls`) - hostnames in the certificate served on port 443. Only works for certificates from a trusted CA, and opens a connection to the target.

### Options

| Option | Description |
|---|---|
| `-f FILE`, `--file FILE` | Read targets from a file, one per line. Lines starting with `#` are ignored |
| `--geo` | Include IP geolocation |
| `--tls` | Include names from the port-443 TLS certificate |
| `--no-web` | Skip the HackerTarget hosted-domains lookup, so nothing is sent to that service |
| `--json` | Output JSON instead of text |
| `--timeout N` | Network timeout in seconds (default 8) |

Targets can also be piped in, one per line: `type targets.txt | python reverse_ip.py` (PowerShell) or `cat targets.txt | python3 reverse_ip.py` (macOS/Linux).

### Example output

```
=== https://www.example.com/page  ->  93.184.216.34
  Host: www.example.com
  PTR records:
    - (names registered for the IP)
  Forward-confirmed:
    (none)
  Hosted domains (3):
    - example.com
    - ...
```

(Illustrative only; real results depend on the IP.)

---

## find_ip.py

### Usage

```
python find_ip.py                       # your local and public IP
python find_ip.py google.com            # IPs of a domain
python find_ip.py google.com bbc.co.uk
python find_ip.py -f domains.txt
python find_ip.py google.com --json
```

- With **no arguments** it shows your hostname, local IPv4/IPv6 addresses, and your public IP (looked up via ipify.org). *(public IP is online)*
- With **domains** it lists every IPv4 and IPv6 address the domain resolves to. Full links are accepted; the domain is extracted.

### Options

| Option | Description |
|---|---|
| `-f FILE`, `--file FILE` | Read domains from a file, one per line |
| `--json` | Output JSON |
| `--timeout N` | Timeout for the public-IP lookup (default 6) |

---

## External services

Some features send the IP or your request to third parties. Skip them if that matters to you.

| Feature | Service | Notes |
|---|---|---|
| Hosted domains | HackerTarget (`api.hackertarget.com`) | Free tier is rate-limited. Disable with `--no-web` |
| Geolocation | ipinfo.io | Free tier, no key, rate-limited. Only runs with `--geo` |
| Your public IP | ipify.org, then icanhazip.com | Only runs when `find_ip.py` has no domain arguments |

Everything else (DNS lookups, TLS certificate reads) goes through your own system's resolver or directly to the target.

## Limitations

- **Geolocation is approximate.** It is usually reliable at the country level and often at the city level, but never down to a street address. VPNs, mobile carriers, and cloud or CDN IPs often resolve to the provider's location rather than the user's.
- **Hosted-domain lists can be incomplete or huge.** Shared hosting and CDNs may return hundreds of domains, and the free API has daily limits.
- **Many IPs have no PTR record.** An empty PTR result is normal.
- **Private addresses** (such as `192.168.x.x`) are looked up locally only; web and geolocation lookups are skipped.

## Troubleshooting

| Problem | Fix |
|---|---|
| `can't open file ... No such file or directory` | Run the command from the folder where the script is saved (`cd` to it) |
| `python3` isn't recognized or opens the Microsoft Store | Use `python` or `py` instead |
| `rate limit reached` or `API count exceeded` | The free service limit was hit. Wait, or use `--no-web` / skip `--geo` |
| `could not resolve` | The domain doesn't exist, was mistyped, or you're offline |
| `request failed` | No internet connection, or a firewall is blocking the service |

## Responsible use

These tools only perform passive lookups, which are generally fine. Note that `--tls` opens a connection to port 443 on the target. Only look up systems you are allowed to examine, and follow the terms of the services listed above.
