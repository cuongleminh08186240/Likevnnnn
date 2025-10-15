import os, sys, threading, ctypes, winsound, keyboard, pydivert, time
from colorama import init, Fore
import subprocess

init(autoreset=True)


FILTER_TELE = "outbound and udp.PayloadLength >= 24 and udp.PayloadLength <= 68"
FILTER_FREEZE = "udp.PayloadLength>= 25 && inbound && not tcp"
FILTER_GHOST = "(udp.DstPort>=10011 and udp.DstPort<=10020) and udp.PayloadLength>=50 && udp.PayloadLength<=300"


if not ctypes.windll.shell32.IsUserAnAdmin():
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, sys.argv[0], None, 1)
    sys.exit()


tele_mode = False
ghost_mode = False
freeze_mode = False
packet_tele, packet_ghost, packet_freeze = [], [], []
lock = threading.Lock()
running = True

states = {
    "Freeze Enemy": False,
    "Ghost Hack": False,
    "Telekill Infinite": False
}

hotkeys = {
    "Freeze Enemy": None,
    "Ghost Hack": None,
    "Telekill Infinite": None
}


def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def beep_on():
    winsound.Beep(1000, 150)

def beep_off():
    winsound.Beep(500, 150)

def print_panel():
    clear_screen()
    print("=== Cường ===\n")
    for key in ["Freeze Enemy", "Ghost Hack", "Telekill Infinite"]:
        status = states[key]
        color = Fore.GREEN if status else Fore.RED
        text_status = "[ON]" if status else "[OFF]"
        print(f"{key.ljust(18)} {color}{text_status}")
    print("\nNhấn 'ESC' hoặc F10 để thoát.")
    print("Chờ phím hotkey để bật/tắt.")

def print_sethotkey_intro():
    clear_screen()
    print("=== Cường ===\n")
    print("Nhấn 3 phím khác nhau để gán hotkey:")
    print("1. Freeze Enemy")
    print("2. Ghost Hack")
    print("3. Telekill Infinite")
    print("(Nhấn ESC để bỏ qua từng mục nếu muốn)\n")

def get_hotkey(prompt):
    print(prompt)
    while True:
        event = keyboard.read_event()
        if event.event_type == keyboard.KEY_DOWN:
            if event.name == 'esc':
                print("Bỏ qua...")
                return None
            else:
                print(f"{event.name.upper()} được chọn.")
                return event.name


def toggle_feature(name, mode_flag, packet_list, filter_rule):
    global states
    if mode_flag[0]:
        with lock:
            mode_flag[0] = False
            to_send = list(packet_list)
            packet_list.clear()
        states[name] = False
        beep_off()
        if to_send:
            threading.Thread(target=lambda: send_packets(to_send, filter_rule), daemon=True).start()
    else:
        with lock:
            mode_flag[0] = True
            packet_list.clear()
        states[name] = True
        beep_on()
    print_panel()

def toggle_tele():
    toggle_feature("Telekill Infinite", [globals()["tele_mode"]], packet_tele, FILTER_TELE)
    globals()["tele_mode"] = not globals()["tele_mode"]

def toggle_ghost():
    toggle_feature("Ghost Hack", [globals()["ghost_mode"]], packet_ghost, FILTER_GHOST)
    globals()["ghost_mode"] = not globals()["ghost_mode"]

def toggle_freeze():
    toggle_feature("Freeze Enemy", [globals()["freeze_mode"]], packet_freeze, FILTER_FREEZE)
    globals()["freeze_mode"] = not globals()["freeze_mode"]


def send_packets(packets, filter_rule):
    try:
        with pydivert.WinDivert(filter_rule, layer=pydivert.Layer.NETWORK) as sender:
            for pkt in packets:
                try:
                    pkt_rebuilt = pydivert.Packet(pkt.raw, pkt.interface, pkt.direction)
                    sender.send(pkt_rebuilt)
                except:
                    pass
    except Exception as e:
        print(f"Lỗi gửi packet: {e}")

def divert_packets():
    global tele_mode, ghost_mode, freeze_mode
    try:
        combined_filter = f"({FILTER_TELE}) or ({FILTER_GHOST}) or ({FILTER_FREEZE})"
        with pydivert.WinDivert(combined_filter) as w:
            for packet in w:
                if not running:
                    break
                handled = False
                with lock:
                    if tele_mode and packet.udp and packet.direction == pydivert.Direction.OUTBOUND and 24 <= packet.udp.payload_len <= 68:
                        packet_tele.append(packet); handled = True
                    elif ghost_mode and packet.udp and packet.direction == pydivert.Direction.OUTBOUND and 50 <= packet.udp.payload_len <= 300:
                        packet_ghost.append(packet); handled = True
                    elif freeze_mode and packet.udp and packet.direction == pydivert.Direction.INBOUND and packet.udp.payload_len >= 25:
                        packet_freeze.append(packet); handled = True
                if not handled:
                    try:
                        w.send(packet)
                    except:
                        pass
    except Exception as e:
        print(f"Lỗi divert: {e}")


def status_window():
    """Cửa sổ phụ để show trạng thái"""
    while running:
        os.system("cls")
        print("=== Cường  ===\n")
        for k, v in states.items():
            color = Fore.GREEN if v else Fore.RED
            print(f"{k.ljust(18)} {color}{'ON' if v else 'OFF'}")
        print("\nĐây là đệ cường hackgams:)).")
        time.sleep(1)

def open_second_console():
    threading.Thread(target=status_window, daemon=True).start()


def main():
    global hotkeys, running
    print_sethotkey_intro()
    freeze_key = get_hotkey("Nhấn phím cho [Freeze Enemy]:")
    ghost_key = get_hotkey("Nhấn phím cho [Ghost Hack]:")
    telekill_key = get_hotkey("Nhấn phím cho [Telekill Infinite]:")

    hotkeys.update({
        "Freeze Enemy": freeze_key,
        "Ghost Hack": ghost_key,
        "Telekill Infinite": telekill_key
    })

    print_panel()
    threading.Thread(target=divert_packets, daemon=True).start()
    open_second_console()

    while True:
        event = keyboard.read_event()
        if event.event_type == keyboard.KEY_DOWN:
            if event.name in ['esc', 'f10']:
                print("Thoát chương trình paipai")
                running = False
                break
            if hotkeys["Freeze Enemy"] and event.name == hotkeys["Freeze Enemy"]:
                toggle_freeze()
            elif hotkeys["Ghost Hack"] and event.name == hotkeys["Ghost Hack"]:
                toggle_ghost()
            elif hotkeys["Telekill Infinite"] and event.name == hotkeys["Telekill Infinite"]:
                toggle_tele()

if __name__ == "__main__":
    main()
