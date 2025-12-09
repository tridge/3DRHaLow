// SiK Radio compatibility for ArduPilot/Mission Planner
// Based on: https://github.com/ArduPilot/SiK/blob/master/Firmware/radio/at.c

#include "atcmd.h"

#ifdef CONFIG_ATCMD_SIK

typedef struct
{
	uint16_t network_id;
	uint8_t tx_power;
	uint16_t frequency;
	uint8_t bandwidth;
	uint32_t serial_speed;
	uint8_t air_speed;
	bool mavlink_enabled;
	uint8_t mavlink_rate;
	bool rssi_reporting;
	bool ecc_enabled;
	uint8_t min_freq;
	uint8_t max_freq;
	uint8_t num_channels;
} sik_radio_params_t;

static sik_radio_params_t g_sik_params = {
	.network_id = 25,
	.tx_power = 2,
	.frequency = 900,
	.bandwidth = 1,
	.serial_speed = 57600,
	.air_speed = 64,
	.mavlink_enabled = true,
	.mavlink_rate = 0,
	.rssi_reporting = true,
	.ecc_enabled = true,
	.min_freq = 900,
	.max_freq = 928,
	.num_channels = 8
};

static int _atcmd_sik_info (int argc, char *argv[])
{
	printf("SiK Radio v1.0 on NRC7394\r\n");
	printf("FW Version: %d.%d.%d\r\n", ATCMD_VER_MAJOR, ATCMD_VER_MINOR, ATCMD_VER_REVISION);
	printf("HW: NRC7394\r\n");
	return ATCMD_SUCCESS;
}

static int _atcmd_sik_param_get (int argc, char *argv[])
{
	if (argc < 1)
		return ATCMD_ERROR_INVAL;
	
	int param_num = atoi(argv[0]);
	
	switch (param_num)
	{
		case 0:
			printf("0\r\n");
			break;
		case 1:
			printf("%lu\r\n", g_sik_params.serial_speed);
			break;
		case 2:
			printf("%u\r\n", g_sik_params.air_speed);
			break;
		case 3:
			printf("%u\r\n", g_sik_params.network_id);
			break;
		case 4:
			printf("%u\r\n", g_sik_params.tx_power);
			break;
		case 5:
			printf("%u\r\n", g_sik_params.ecc_enabled ? 1 : 0);
			break;
		case 6:
			printf("%u\r\n", g_sik_params.mavlink_enabled ? 1 : 0);
			break;
		case 7:
			printf("%u\r\n", g_sik_params.mavlink_rate);
			break;
		case 8:
			printf("%u\r\n", g_sik_params.frequency);
			break;
		case 9:
			printf("%u\r\n", g_sik_params.bandwidth);
			break;
		case 10:
			printf("%u\r\n", g_sik_params.rssi_reporting ? 1 : 0);
			break;
		default:
			return ATCMD_ERROR_INVAL;
	}
	
	return ATCMD_SUCCESS;
}

static int _atcmd_sik_param_set (int argc, char *argv[])
{
	if (argc < 2)
		return ATCMD_ERROR_INVAL;
	
	int param_num = atoi(argv[0]);
	uint32_t value = atoi(argv[1]);
	
	switch (param_num)
	{
		case 1:
			if (value == 9600 || value == 19200 || value == 38400 || 
			    value == 57600 || value == 115200)
			{
				g_sik_params.serial_speed = value;
			}
			else
				return ATCMD_ERROR_INVAL;
			break;
			
		case 2:
			g_sik_params.air_speed = (uint8_t)value;
			break;
			
		case 3:
			if (value <= 255)
				g_sik_params.network_id = (uint16_t)value;
			else
				return ATCMD_ERROR_INVAL;
			break;
			
		case 4:
			if (value <= 3)
			{
				g_sik_params.tx_power = (uint8_t)value;
				uint8_t nrc_power = 10 + (value * 5);
				wifi_api_set_tx_power(TX_POWER_FIXED, nrc_power);
			}
			else
				return ATCMD_ERROR_INVAL;
			break;
			
		case 5:
			g_sik_params.ecc_enabled = (value != 0);
			break;
			
		case 6:
			g_sik_params.mavlink_enabled = (value != 0);
			break;
			
		case 7:
			g_sik_params.mavlink_rate = (uint8_t)value;
			break;
			
		case 8:
			if (value >= 900 && value <= 928)
			{
				g_sik_params.frequency = (uint16_t)value;
			}
			else
				return ATCMD_ERROR_INVAL;
			break;
			
		case 9:
			if (value == 1 || value == 2 || value == 4)
			{
				g_sik_params.bandwidth = (uint8_t)value;
			}
			else
				return ATCMD_ERROR_INVAL;
			break;
			
		case 10:
			g_sik_params.rssi_reporting = (value != 0);
			break;
			
		default:
			return ATCMD_ERROR_INVAL;
	}
	
	return ATCMD_SUCCESS;
}

static int _atcmd_sik_factory_reset (int argc, char *argv[])
{
	g_sik_params.network_id = 25;
	g_sik_params.tx_power = 2;
	g_sik_params.frequency = 900;
	g_sik_params.bandwidth = 1;
	g_sik_params.serial_speed = 57600;
	g_sik_params.air_speed = 64;
	g_sik_params.mavlink_enabled = true;
	g_sik_params.mavlink_rate = 0;
	g_sik_params.rssi_reporting = true;
	g_sik_params.ecc_enabled = true;
	return ATCMD_SUCCESS;
}

static int _atcmd_sik_reset (int argc, char *argv[])
{
	_delay_ms(100);
	system_modem_api_sw_reset();
	return ATCMD_SUCCESS;
}

static int _atcmd_sik_register (int argc, char *argv[])
{
	return ATCMD_ERROR_NOTSUPP;
}

int _atcmd_sik_override_handler (char *cmd, int len)
{
	char *cmd_clean = cmd;
	int cmd_len = len;
	
	while (cmd_len > 0 && (cmd_clean[cmd_len-1] == '\r' || cmd_clean[cmd_len-1] == '\n'))
		cmd_len--;
	cmd_clean[cmd_len] = '\0';
	
	if (cmd_len >= 2 && cmd_clean[0] == 'A' && cmd_clean[1] == 'T')
	{
		if (cmd_len == 2)
			return -1;
		
		if (cmd_len == 3 && cmd_clean[2] == 'I')
		{
			_atcmd_sik_info(0, NULL);
			ATCMD_MSG_RETURN(NULL, ATCMD_SUCCESS);
			return ATCMD_SUCCESS;
		}
		
		if (cmd_len == 3 && cmd_clean[2] == '&')
		{
			_atcmd_sik_factory_reset(0, NULL);
			ATCMD_MSG_RETURN(NULL, ATCMD_SUCCESS);
			return ATCMD_SUCCESS;
		}
		
		if (cmd_len == 3 && cmd_clean[2] == 'Z')
			return -1;
		
		if (cmd_len >= 4 && cmd_clean[2] == 'S')
		{
			char *param_str = &cmd_clean[3];
			char *eq_pos = strchr(param_str, '=');
			char *q_pos = strchr(param_str, '?');
			
			if (q_pos && !eq_pos)
			{
				*q_pos = '\0';
				char *argv[] = { param_str };
				int ret = _atcmd_sik_param_get(1, argv);
				ATCMD_MSG_RETURN(NULL, ret);
				return ret;
			}
			else if (eq_pos)
			{
				*eq_pos = '\0';
				char *value_str = eq_pos + 1;
				char *argv[] = { param_str, value_str };
				int ret = _atcmd_sik_param_set(2, argv);
				ATCMD_MSG_RETURN(NULL, ret);
				return ret;
			}
		}
		
		if (cmd_len >= 4 && cmd_clean[2] == '+')
			return -1;
	}
	
	return -1;
}

int atcmd_sik_enable (void)
{
	return 0;
}

void atcmd_sik_disable (void)
{
}

sik_radio_params_t *atcmd_sik_get_params (void)
{
	return &g_sik_params;
}

#endif

