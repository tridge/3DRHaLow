# Top-level Makefile for 3DR HaLow SDK
# Wraps the package build system and provides flash targets

# Configuration
APP_NAME ?= ATCMD_UART
FLASH_SIZE ?= 4M
SERIAL_PORT ?= /dev/ttyUSB0

# Directories
SDK_DIR := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
PACKAGE_DIR := $(SDK_DIR)package
TOOLS_DIR := $(SDK_DIR)tools
BOOTLOADER_DIR := $(PACKAGE_DIR)/tools/external/firmware

# Build output path
ifeq ($(FLASH_SIZE),2M)
    ALIAS := 2m
    OUT_DIR := $(PACKAGE_DIR)/out/nrc7394/standalone_xip/$(APP_NAME)
    OUTPUT_NAME := nrc7394_standalone_xip_$(APP_NAME)_2M
else
    ALIAS :=
    OUT_DIR := $(PACKAGE_DIR)/out/nrc7394/standalone_xip/$(APP_NAME)
    OUTPUT_NAME := nrc7394_standalone_xip_$(APP_NAME)_4M
endif

# Bootloader files (pre-built)
BOOTLOADER_2ND := $(BOOTLOADER_DIR)/nrc7394_boot.bin
BOOTLOADER_XIP := $(BOOTLOADER_DIR)/nrc7394_boot_xip.bin

# Firmware binary (built)
FIRMWARE_BIN := $(OUT_DIR)/$(OUTPUT_NAME).bin

.PHONY: all build clean distclean flash select help

all: build

# Select target and build
build:
ifeq ($(ALIAS),)
	$(MAKE) -C $(PACKAGE_DIR) select target=nrc7394.sdk.release APP_NAME=$(APP_NAME)
else
	$(MAKE) -C $(PACKAGE_DIR) select target=nrc7394.sdk.release+$(ALIAS) APP_NAME=$(APP_NAME)
endif
	$(MAKE) -C $(PACKAGE_DIR)

# Just run make in package dir (after select)
make:
	$(MAKE) -C $(PACKAGE_DIR)

clean:
	$(MAKE) -C $(PACKAGE_DIR) clean

distclean:
	$(MAKE) -C $(PACKAGE_DIR) distclean

# Flash firmware to device
# Requires: pyserial (pip install pyserial)
flash: $(FIRMWARE_BIN)
	@echo "Flashing $(FIRMWARE_BIN) to $(SERIAL_PORT)"
	python3 $(TOOLS_DIR)/FirmwareUploader_manager.py \
		--port $(SERIAL_PORT) \
		--firmware $(FIRMWARE_BIN)

# Flash with custom paths (for advanced use)
flash-custom:
	@test -n "$(FIRMWARE)" || (echo "Usage: make flash-custom FIRMWARE=path/to/firmware.bin [SERIAL_PORT=/dev/ttyUSB0]" && exit 1)
	python3 $(TOOLS_DIR)/FirmwareUploader_manager.py \
		--port $(SERIAL_PORT) \
		--firmware $(FIRMWARE)

# Show build info
info:
	@echo "APP_NAME:       $(APP_NAME)"
	@echo "FLASH_SIZE:     $(FLASH_SIZE)"
	@echo "SERIAL_PORT:    $(SERIAL_PORT)"
	@echo "OUTPUT_NAME:    $(OUTPUT_NAME)"
	@echo "FIRMWARE_BIN:   $(FIRMWARE_BIN)"
	@echo "BOOTLOADER_2ND: $(BOOTLOADER_2ND)"
	@echo "BOOTLOADER_XIP: $(BOOTLOADER_XIP)"

help:
	@echo "3DR HaLow SDK Build System"
	@echo ""
	@echo "Usage: make [target] [options]"
	@echo ""
	@echo "Targets:"
	@echo "  build       - Build firmware (default)"
	@echo "  clean       - Clean build artifacts"
	@echo "  distclean   - Full clean including target selection"
	@echo "  flash       - Flash firmware to device"
	@echo "  flash-custom- Flash custom firmware: make flash-custom FIRMWARE=path/to/fw.bin"
	@echo "  info        - Show current build configuration"
	@echo "  help        - Show this help"
	@echo ""
	@echo "Options:"
	@echo "  APP_NAME=<name>     Application to build (default: ATCMD_UART)"
	@echo "  FLASH_SIZE=<size>   Flash size: 4M or 2M (default: 4M)"
	@echo "  SERIAL_PORT=<port>  Serial port for flashing (default: /dev/ttyUSB0)"
	@echo ""
	@echo "Examples:"
	@echo "  make                              # Build ATCMD_UART for 4MB flash"
	@echo "  make APP_NAME=ATCMD_HSPI          # Build HSPI variant"
	@echo "  make FLASH_SIZE=2M                # Build for 2MB flash"
	@echo "  make APP_NAME=sample_tcp_client   # Build sample application"
	@echo "  make flash SERIAL_PORT=/dev/ttyACM0"
	@echo ""
	@echo "Available applications in package/sdk/apps/:"
	@echo "  ATCMD_UART, ATCMD_HSPI, hello_world, sample_tcp_client,"
	@echo "  sample_udp_server, sample_mqtt, sample_http, sample_softap, ..."
