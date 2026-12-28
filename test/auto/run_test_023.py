"""Run the transport-loss test against a loopback ADB peer."""
import pathlib
import socket
import struct
import subprocess
import sys
import threading


def serve(listener):
    connection, _ = listener.accept()
    with connection, connection.makefile("rb") as packets:
        while header := packets.read(24):
            command, local, _, length, _, _ = struct.unpack("<6I", header)
            payload = packets.read(length)
            name = command.to_bytes(4, "little")
            if name == b"CNXN":
                response = b"device::features=shell_v2;\0"
                send_packet(connection, b"CNXN", 0x01000001, 4096, response)
            elif name == b"OPEN":
                send_packet(connection, b"OKAY", 1, local)
                if b"disconnect" in payload:
                    return
            elif name == b"CLSE":
                send_packet(connection, b"CLSE", 1, local)


def send_packet(connection, name, arg0, arg1, payload=b""):
    cmd = int.from_bytes(name, "little")
    header = struct.pack("<6I", cmd, arg0, arg1, len(payload), sum(payload),
                         cmd ^ 0xffffffff)
    connection.sendall(header + payload)


if __name__ == "__main__":
    binary = pathlib.Path(sys.argv[1]).resolve()
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        threading.Thread(target=serve, args=(listener,), daemon=True).start()
        subprocess.run([binary, "127.0.0.1:%d" % listener.getsockname()[1]],
                       check=True, timeout=25)
