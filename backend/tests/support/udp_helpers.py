"""Small helpers shared by the loopback-UDP tests."""
import socket
import time


def wait_for(predicate, timeout=2.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("Expected UDP observation did not arrive")


def send_state(controller, text):
    """Deliver a Tello state datagram to the controller's state port, as the aircraft would."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.sendto(text.encode("ascii"), ("127.0.0.1", controller.transport.state.port))
