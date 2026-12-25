# Python honeypot

## Purpose and role

A honeypot is a service with no legitimate users, so every connection to it is worth recording. This one is **low-interaction**: it imitates a greeting, reads a little, logs it and closes. It never executes or interprets what a client sends. It uses only the Python standard library.

| Service | Real port | Practice port | What the client sees |
|---|---|---|---|
| FTP | 21 | 2121 | `220 FTP server ready`, then `530 Login incorrect.` after any input |
| SSH | 22 | 2222 | An OpenSSH-style version banner |
| HTTP | 80 | 8080 | `200 OK`, `Server: Apache`, "It works!" |
| HTTPS | 443 | 8443 | The same page over TLS, when a certificate is given |

From the WAN, only port 22 is published.

## Files

All in [`lab-kit/4-yassine-honeypot/`](../lab-kit/4-yassine-honeypot/):

| File | Purpose |
|---|---|
| `honeypot.py` | The server |
| `honeypot.service` | systemd unit with sandboxing |
| `multi_client_test.py` | Concurrency test with one deliberately silent client |
| `sequential_server.py` | Single-threaded server, for comparison |
| `netplan-honeypot.yaml` | Fixed address for the solo build stage |

## TCP socket programming

| Call | Meaning |
|---|---|
| `socket(AF_INET, SOCK_STREAM)` | Create an IPv4 TCP socket |
| `setsockopt(SO_REUSEADDR)` | Allow a quick restart on the same port |
| `bind()` | Attach the socket to an address and port |
| `listen(50)` | Accept connections into a queue of up to 50 |
| `accept()` | Wait for one client and return a **new** socket for it |
| `sendall()`, `recv()` | Exchange bytes |
| `close()` | End the connection |

TCP is a byte stream with no message boundaries, so `receive()` keeps reading until it sees the end marker (a newline, or an empty line for HTTP), reaches 4,096 bytes, the client closes, or time runs out.

## Architecture and multithreading

```text
main thread
├── listener thread: port 21  --> one client thread per connection
├── listener thread: port 22  --> one client thread per connection
├── listener thread: port 80  --> one client thread per connection
└── listener thread: port 443 --> one client thread per connection
```

The listener accepts, starts a thread, and returns at once to `accept()`:

```python
conn, address = server.accept()
if not self.reserve(address[0]):
    conn.close()
    continue
threading.Thread(target=self.handle, args=(conn, address, service, port),
                 name=f"client-{service}-{address[1]}", daemon=True).start()
```

The excerpt omits worker startup error handling. If startup fails, the listener releases the reservation and closes the socket.

CPython's global interpreter lock lets one thread run Python code at a time. That does not matter much here, because the threads spend their time waiting on the network, and waiting releases the lock.

The TLS handshake runs in the client thread, so a slow HTTPS client cannot stall `accept()`.

## Client connection lifecycle

```mermaid
sequenceDiagram
    participant C as Client
    participant L as Listener thread
    participant T as Client thread
    participant F as events.json

    C->>L: TCP connect
    L->>L: acquire one of 100 slots
    alt no slot free
        L-->>C: close
    else slot acquired
        L->>T: start thread
        L->>L: back to accept
        T->>C: TLS handshake on HTTPS
        T->>C: banner on FTP and SSH
        C->>T: data
        T->>C: fixed reply on FTP and HTTP
        T->>C: close
        T->>F: lock, append one JSON line, unlock
        T->>T: release slot
    end
```

## Locks, semaphores and timeouts

| Mechanism | Setting | Protects against |
|---|---|---|
| `threading.Lock` (mutex) | Around each log write | Two threads mixing their lines |
| `BoundedSemaphore` | 100 clients | Unlimited thread creation |
| Deadline | 30 s per connection | Clients that connect and stay silent |
| `MAX_RECV` | 4,096 bytes | Oversized input |
| `MAX_LOGGED` | 512 characters | Log flooding |

The deadline covers the whole exchange, so sending one byte at a time does not extend it.

## JSON event logging

One line per connection, written when it ends:

```json
{"timestamp": "2026-12-25T16:26:40.740+00:00", "remote_ip": "127.0.0.1",
 "remote_port": 35712, "local_port": 2121, "service": "ftp",
 "data": "PASS [removed]", "outcome": "connection_error", "duration_ms": 0,
 "thread": "client-ftp-35712", "honeypot": "lab-honeypot"}
```

This example comes from a practice run made while preparing this repository; it is wrapped here for reading. `outcome` is `ok`, `timeout`, `tls_error` or `connection_error`. Unprintable characters are replaced with dots.

## Sensitive data redaction

Before writing, three patterns replace values with `[removed]`:

- FTP-style `PASS <value>` lines
- `Authorization:`, `Proxy-Authorization:` and `Cookie:` headers
- `password=`, `passwd=`, `pwd=`, `token=` and `secret=` parameters

**Limit:** other formats pass through. For example, a JSON body such as `{"password": "..."}` is logged unchanged. User names sent in `USER` lines or form fields are kept.

## Installation and configuration

```bash
# SSH must give up port 22 first (the kit moves it to 2222)
echo "Port 2222" | sudo tee /etc/ssh/sshd_config.d/10-lab-port.conf
sudo systemctl daemon-reload && sudo systemctl restart ssh.socket

cd lab-kit/4-yassine-honeypot
sudo useradd --system --no-create-home --shell /usr/sbin/nologin honeypot
sudo mkdir -p /opt/honeypot /etc/honeypot
sudo cp honeypot.py /opt/honeypot/
sudo openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 365 \
  -keyout /etc/honeypot/honeypot.key -out /etc/honeypot/honeypot.crt \
  -subj "/CN=honeypot.lab.test"
sudo chown root:honeypot /etc/honeypot/honeypot.key
sudo chmod 640 /etc/honeypot/honeypot.key
sudo cp honeypot.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now honeypot
```

If SSH access is not needed, disabling it is the other way to free port 22.

### systemd service

| Directive | Effect |
|---|---|
| `User=honeypot` | Runs without root |
| `AmbientCapabilities=CAP_NET_BIND_SERVICE` | The only privilege: ports below 1024 |
| `NoNewPrivileges`, `ProtectSystem=strict`, `ProtectHome` | No privilege gain, read-only system, no home access |
| `PrivateTmp`, `PrivateDevices` | Isolated temporary files and devices |
| `RestrictAddressFamilies=AF_INET AF_UNIX` | No other socket types |
| `LogsDirectory=honeypot` | Creates `/var/log/honeypot` |
| `Restart=on-failure` | Restarts after a crash |

## Verification

```bash
systemctl status honeypot --no-pager
sudo ss -ltnp | grep python3                    # ports 21, 22, 80, 443
curl -s  http://172.16.0.11/test
curl -sk https://172.16.0.11/test
echo "SSH-2.0-test" | nc -q1 172.16.0.11 22
sudo tail -n 3 /var/log/honeypot/events.json
python3 multi_client_test.py 172.16.0.11 21     # concurrency
```

## Sequential against multithreaded

Client 0 connects and stays silent for 5 seconds. The test measures how long the **other** clients wait for their banner.

| Setup | Clients | Median | Slowest | Source |
|---|---|---|---|---|
| Threaded, honeypot VM, practice mode | 5 | 8.5 ms | 20.3 ms | Console output, 23 December |
| Threaded, honeypot VM, practice mode | 50 | 12.8 ms | 22.8 ms | Console output, 23 December |
| Sequential, honeypot VM | 5 | 4,501.8 ms | 4,505.6 ms | Console output, 23 December |
| Threaded, installed service, port 21 | 5 | 3.8 ms | 5.1 ms | Console output, 24 December |
| Threaded, this repository's check, loopback | 5 | 1.1 ms | 1.3 ms | Reproduced |
| Threaded, this repository's check, loopback | 50 | 4.3 ms | 6.3 ms | Reproduced |
| Sequential, this repository's check | 5 | 4,502.1 ms | 4,502.2 ms | Reproduced |

In a run from Kali through pfSense on 24 December, the log excerpt shows five other connections lasting 18 to 36 ms while client 0's lasted 5,015 ms. The team guide also quotes a 56.9 ms median for a run through the firewall; its raw output is not in the project files.

The sequential server makes everyone wait for the silent client, because it cannot call `accept()` again until it has finished.

## Security considerations

The [systemd unit](../lab-kit/4-yassine-honeypot/honeypot.service) now limits each IP to 16 concurrent connections across all services. The process limit remains 100. Direct runs default to `--per-ip 0` so the original 50-client loopback benchmark remains possible. Shared NAT addresses also share the limit. These settings limit concurrency, not connection frequency.

The worker returns its slot even when a write fails. The error goes to stderr and the missing event cannot be recovered. Run `make check` from the root to exercise this failure and verify that capacity returns.

The optional [logrotate policy](../lab-kit/4-yassine-honeypot/honeypot.logrotate) belongs in `/etc/logrotate.d/honeypot` on the service VM. It retains seven rotations and checks the 10 MiB threshold when logrotate runs. The writer reopens the file per event. Validate ownership and Wazuh ingestion across a rotation before relying on it. The original lab evidence predates these changes.

- A careful attacker can tell the services are fake.
- The honeypot shares the DMZ with real servers; a production design would isolate it.
- For very large numbers of clients, an event loop such as `asyncio` would use less memory than one thread each.

## Results

The installed service was confirmed active and enabled, listening on ports 21, 22, 80 and 443 (console output). In practice tests, 5 and 50 connections produced exactly 5 and 50 events.

![Wazuh listing honeypot connections from 10.0.0.5 as rule 100101](../assets/screenshots/wazuh/honeypot-rules-100101.jpg)

*Connections from Kali to port 22, recorded by the honeypot and raised as Wazuh rule 100101.*
