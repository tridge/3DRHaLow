#!/usr/bin/env python3

NRC7394_BP_MANAGER_VERSION = 2

# NRC7394 Boot Protocol Manager
# Dareun Geum (Newracom) - 05/20/2025

# <Update Note>
# [03/12/2025] (V1) First version.
# [05/20/2025] (V2) Flash CRC log type fix.

################
## PARAMETERS ##
################

## [Warning]
## Enabling DEBUG_LOG_FILE_ENABLE can significantly slow down the program operation.

DEBUG_SEND_RECV              = True 
DEBUG_SEND_RECV_BYTE_ANAYSIS = False
DEBUG_LOG_FILE_ENABLE        = False
DEBUG_LOG_FILE_PATH          = "./bp_manager_log.txt"
DISPLAY_PROGRESS_TIME        = False
SILENCE_LOG                  = False

##########
## CODE ##
##########

import argparse
import os
import sys
import time
import serial
import struct
import zlib

PROT_SOH                       = 0x01
PROT_STX                       = 0x02
PROT_ETX                       = 0x03
PROT_EOT                       = 0x04

PROT_STORE_MEM_REQ             = 0x23
PROT_STORE_MEM_RES             = 0x24
PROT_STORE_FLASH_REQ           = 0x25
PROT_STORE_FLASH_RES           = 0x26
PROT_RUN                       = 0x2B
PROT_REMAP                     = 0x32
PROT_REMAP_RES                 = 0x33
PROT_ERASE_FLASH_REQ           = 0x2C
PROT_ERASE_FLASH_RES           = 0x2D
PROT_SF_UPDATE_FW_INFO_REQ     = 0x5A
PROT_SF_UPDATE_FW_INFO_RES     = 0x5B
PROT_SF_GET_MAX_FLASH_SIZE_REQ = 0x74
PROT_SF_GET_MAX_FLASH_SIZE_RES = 0x75
PROT_CRC_REQ                   = 0x95
PROT_CRC_RES                   = 0x96

PAYLOAD_MAX = 4096

def LOG(message):
	if not SILENCE_LOG:
		print(message, end='\n')
	if DEBUG_LOG_FILE_ENABLE:
		with open(DEBUG_LOG_FILE_PATH, "a") as f:
			f.write(message + "\n")

def LOG_ERROR(message):
	LOG("[ERROR] %s" % (message))

def LOG_PROGRESS(message, init_time):
	line = "[PROGRESS] %s" % (message)
	if DISPLAY_PROGRESS_TIME:
		elapsed_time = time.time() - init_time
		line = "%s (elapsed time=%.2fs)" % (line, elapsed_time)
	LOG(line)

def LOG_RECV_SEND(recv_send, cmd, length, option_a, option_b):
	prefix = "[SEND]" if recv_send else "[RECV]"
	LOG("%s CMD=0x%02x OPTION_A=0x%08x OPTION_B=0x%04x LENGTH=%d" % (prefix, cmd, option_a, option_b, length))

def LOG_BYTES(recv_send, b):
	prefix = "[SEND-BYTES]" if recv_send else "[RECV-BYTES]"
	bytes_per_line = 16
	n = len(b)
	for i in range(0, n, bytes_per_line):
		byte_row = " ".join(["%02X" % (x) for x in b[i:i + bytes_per_line]])
		LOG("%s %s" % (prefix, byte_row))

def error_and_exit(message):
	LOG_ERROR(message)
	sys.exit(1)

def print_progress_bar(current, total, bar_length=40):
	"""Print a progress bar to stderr."""
	if SILENCE_LOG:
		return
	percent = current / total if total > 0 else 1.0
	filled = int(bar_length * percent)
	bar = '=' * filled + '-' * (bar_length - filled)
	size_kb = current / 1024
	total_kb = total / 1024
	sys.stderr.write('\r[%s] %.1f%% (%.1f/%.1f KB)' % (bar, percent * 100, size_kb, total_kb))
	sys.stderr.flush()
	if current >= total:
		sys.stderr.write('\n')

def checksum(b):
	return (~sum(b) & 0xff)

def read_bp_packet(u):
	packet = u.read(16)
	if DEBUG_SEND_RECV_BYTE_ANAYSIS:
		LOG_BYTES(False, packet)
	if len(packet) < 16:
		error_and_exit("Header length is too short (%d)." % (len(packet)))
	if packet[0] != PROT_SOH:
		error_and_exit("Start-of-header (SOH/0x01) byte is missing.")
	if packet[12] != PROT_STX:
		error_and_exit("Start-of-text (STX/0x02) byte is missing.")
	total_length = struct.unpack('<H', packet[2:4])[0]
	body_length  = total_length - 16
	if checksum(packet[1:12]) != 0:
		error_and_exit("Header checksum mismatch.")
	if body_length > 0:
		packet += u.read(body_length)
	if DEBUG_SEND_RECV_BYTE_ANAYSIS:
		LOG_BYTES(False, packet[16:])
	csum = checksum(packet)
	if checksum(packet) != 0:
		error_and_exit("Packet checksum mismatch.")
	(cmd, length, option_a, option_b) = struct.unpack('<BHIH', packet[1:10])
	if DEBUG_SEND_RECV:
		LOG_RECV_SEND(False, cmd, length, option_a, option_b)
	if packet[-3] != PROT_ETX:
		error_and_exit("End-of-text (ETX/0x03) byte is missing.")
	if packet[-1] != PROT_EOT:
		error_and_exit("End-of-transmission (EOT/0x04) byte is missing.")
	payload = packet[14:-3] if (body_length > 0) else None
	return (cmd, length, option_a, option_b, payload)

def write_bp_packet(uart, cmd, option_a, option_b, payload):
	length = 16
	if payload != None:
		length += len(payload)
	b = bytearray(struct.pack('<BBHIHH', PROT_SOH, cmd, length, option_a, option_b, 0))
	b[11] = checksum(b[1:])
	b += struct.pack('<B', PROT_STX)
	if payload != None:
		b += payload
	b += struct.pack('<BBB', PROT_ETX, 0, PROT_EOT)
	b[-2] = checksum(b)
	uart.write(b)
	if DEBUG_SEND_RECV_BYTE_ANAYSIS:
		LOG_BYTES(True, b)
	if DEBUG_SEND_RECV:
		LOG_RECV_SEND(True, cmd, length, option_a, option_b)

def query(uart, req_cmd, res_cmd, option_a, option_b, payload):
	write_bp_packet(uart, req_cmd, option_a, option_b, payload)
	if res_cmd == None: #For no-ACK packet. (e.g., cmd_run)
		return None
	response = (rx_cmd, rx_length, rx_option_a, rx_option_b, rx_payload) = read_bp_packet(uart)
	if res_cmd != rx_cmd:
		error_and_exit("Packet response command mismatch.")
	return response

def query_simple(uart, req_cmd, res_cmd, option_a, option_b, payload):
	query(uart, req_cmd, res_cmd, option_a, option_b, payload)

def cmd_store_mem_req(uart, address, data):
	query_simple(uart, PROT_STORE_MEM_REQ, PROT_STORE_MEM_RES, address, len(data), data)

def cmd_store_mem_file(uart, address, file_path):
	file_size = os.path.getsize(file_path)
	bytes_sent = 0
	with open(file_path, "rb") as f:
		while True:
			chunk = f.read(PAYLOAD_MAX)
			chunk_size = len(chunk)
			if chunk_size == 0:
				break
			cmd_store_mem_req(uart, address, chunk)
			address += chunk_size
			bytes_sent += chunk_size
			print_progress_bar(bytes_sent, file_size)

def cmd_run(uart, address):
	res = query_simple(uart, PROT_RUN, None, address, 0, None)
	time.sleep(2)
	return res

def cmd_erase_flash_fw(uart, address, length):
	payload = struct.pack('<I', length)
	query_simple(uart, PROT_ERASE_FLASH_REQ, PROT_ERASE_FLASH_RES, address, 0, payload)

def cmd_sf_get_max_fw_size(uart, offset):
	return query(uart, PROT_SF_GET_MAX_FLASH_SIZE_REQ, PROT_SF_GET_MAX_FLASH_SIZE_RES, offset, 0, None)[2]

def cmd_store_flash_req(uart, address, data):
	query_simple(uart, PROT_STORE_FLASH_REQ, PROT_STORE_FLASH_RES, address, len(data), data)

def cmd_store_flash_file(uart, address, file_path):
	file_size = os.path.getsize(file_path)
	max_file_size = cmd_sf_get_max_fw_size(uart, address)
	if max_file_size < file_size:
		error_and_exit("The binary size (%d bytes) is larger than the available size (%d bytes)." % (file_size, max_file_size))
	bytes_sent = 0
	with open(file_path, "rb") as f:
		while True:
			chunk = f.read(PAYLOAD_MAX)
			chunk_size = len(chunk)
			if chunk_size == 0:
				break
			cmd_store_flash_req(uart, address, chunk)
			address += chunk_size
			bytes_sent += chunk_size
			print_progress_bar(bytes_sent, file_size)

def cmd_store_fw_info(uart, length, crc):
	payload = struct.pack('<II', length, crc)
	query_simple(uart, PROT_SF_UPDATE_FW_INFO_REQ, PROT_SF_UPDATE_FW_INFO_RES, 0, 8, payload)

def cmd_request_crc(uart, address, length):
	payload = struct.pack('<II', address, length)
	return query(uart, PROT_CRC_REQ, PROT_CRC_RES, 0, 8, payload)[2]

def program_xip_binary(uart, address, input_file_path, is_xip_firmware):
	file_size = os.path.getsize(input_file_path)
	cmd_erase_flash_fw(uart, address, file_size)
	cmd_store_flash_file(uart, address, input_file_path)
	with open(input_file_path, "rb") as f:
		crc = zlib.crc32(f.read())
		flash_crc = cmd_request_crc(uart, address, file_size)
		LOG("TRUE CRC=0x%08x / FLASH CRC=0x%08x" % (crc, flash_crc))
	if crc != flash_crc:
		error_and_exit("Flashing fail (CRC mismatch).")
		sys.exit(1)
	if is_xip_firmware:
		cmd_store_fw_info(uart, file_size, crc)

def cmd_run(uart, address):
	res = query_simple(uart, PROT_RUN, None, address, 0, None)
	time.sleep(2)
	return res

def cmd_remap(uart):
	query_simple(uart, PROT_REMAP, PROT_REMAP_RES, 0, 0, None)

def run(serial_port, path_bootloader_2nd, path_xip_boot, path_xip_firmware, path_modemtest_firmware):
	if DEBUG_LOG_FILE_ENABLE:
		if os.path.exists(DEBUG_LOG_FILE_PATH):
			os.remove(DEBUG_LOG_FILE_PATH)
	baudrate_bootloader_rom = 115200
	baudrate_bootloader_2nd = 460800
	address_bootloader_2nd  = 0x10488000
	address_firmware        = 0x10400000
	uart = serial.Serial(serial_port, baudrate_bootloader_rom, timeout = None)
	init_time = time.time()
	LOG_PROGRESS("Loading flash programmer to RAM...", init_time)
	cmd_store_mem_file(uart, address_bootloader_2nd, path_bootloader_2nd)
	LOG_PROGRESS("Starting flash programmer (switching to 460800 baud)...", init_time)
	cmd_run(uart, address_bootloader_2nd)
	uart.baudrate = baudrate_bootloader_2nd
	if path_xip_boot != None:
		LOG_PROGRESS("Programming XIP boot to flash...", init_time)
		program_xip_binary(uart, 0x00000, path_xip_boot, False)
	if path_xip_firmware != None:
		LOG_PROGRESS("Programming firmware to flash...", init_time)
		program_xip_binary(uart, 0x10000, path_xip_firmware, True)
	if path_modemtest_firmware:
		LOG_PROGRESS("Uploading modemtest firmware to RAM...", init_time)
		cmd_store_mem_file(uart, address_firmware, path_modemtest_firmware)
		cmd_remap(uart)
		LOG_PROGRESS("Modemtest upload complete!", init_time)
	else:
		LOG_PROGRESS("Flash programming complete!", init_time)
	uart.close()

if __name__ == "__main__":
	# Default paths (relative to script location)
	script_dir = os.path.dirname(os.path.abspath(__file__))
	default_bootloader = os.path.join(script_dir, "../package/tools/external/firmware/nrc7394_boot.bin")
	default_xip_boot = os.path.join(script_dir, "../package/tools/external/firmware/nrc7394_boot_xip.bin")
	default_firmware = os.path.join(script_dir, "../package/out/nrc7394/standalone_xip/ATCMD_UART/nrc7394_standalone_xip_ATCMD_UART_4M.bin")

	parser = argparse.ArgumentParser(
		description="NRC7394 Firmware Uploader - Flash firmware to NRC7394 HaLow radio",
		formatter_class=argparse.RawDescriptionHelpFormatter,
		epilog="""
Examples:
  %(prog)s --port /dev/ttyUSB0 --firmware firmware.bin
  %(prog)s -p /dev/ttyACM0 -f firmware.bin --quiet
  %(prog)s -p /dev/ttyUSB0 -f firmware.bin --bootloader custom_boot.bin
""")

	parser.add_argument("-p", "--port", required=True,
		help="Serial port (e.g., /dev/ttyUSB0)")
	parser.add_argument("-f", "--firmware", default=default_firmware,
		help="Path to firmware .bin file (default: %(default)s)")
	parser.add_argument("-b", "--bootloader", default=default_bootloader,
		help="Path to 2nd stage bootloader (default: %(default)s)")
	parser.add_argument("--xip-boot-file", default=default_xip_boot,
		help="Path to XIP boot binary (default: %(default)s)")
	parser.add_argument("-m", "--modemtest",
		help="Path to modemtest firmware (optional, for testing)")
	parser.add_argument("-q", "--quiet", action="store_true",
		help="Suppress progress messages")
	parser.add_argument("-v", "--verbose", action="store_true",
		help="Show detailed send/receive logging")
	parser.add_argument("-x", "--xip-boot", action="store_true",
		help="Also program XIP boot (default: only program firmware)")
	parser.add_argument("--version", action="version",
		version="%(prog)s v{}".format(NRC7394_BP_MANAGER_VERSION))

	args = parser.parse_args()

	# Apply debug settings from arguments
	if args.quiet:
		SILENCE_LOG = True
	if args.verbose:
		DEBUG_SEND_RECV = True
	else:
		DEBUG_SEND_RECV = False

	# Resolve paths
	path_bootloader_2nd = args.bootloader
	path_xip_boot = args.xip_boot_file if args.xip_boot else None
	path_xip_firmware = args.firmware
	path_modemtest_firmware = args.modemtest

	# Validate files exist
	if not os.path.exists(path_bootloader_2nd):
		print("Error: Bootloader not found: %s" % path_bootloader_2nd, file=sys.stderr)
		sys.exit(1)
	if path_xip_boot and not os.path.exists(path_xip_boot):
		print("Error: XIP boot not found: %s" % path_xip_boot, file=sys.stderr)
		sys.exit(1)
	if not os.path.exists(path_xip_firmware):
		print("Error: Firmware not found: %s" % path_xip_firmware, file=sys.stderr)
		sys.exit(1)
	if path_modemtest_firmware and not os.path.exists(path_modemtest_firmware):
		print("Error: Modemtest firmware not found: %s" % path_modemtest_firmware, file=sys.stderr)
		sys.exit(1)

	run(args.port, path_bootloader_2nd, path_xip_boot, path_xip_firmware, path_modemtest_firmware)
