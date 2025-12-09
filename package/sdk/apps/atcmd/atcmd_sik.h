#ifndef __NRC_ATCMD_SIK_H__
#define __NRC_ATCMD_SIK_H__

#ifdef CONFIG_ATCMD_SIK

#include "atcmd.h"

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

extern int atcmd_sik_enable (void);
extern void atcmd_sik_disable (void);
extern sik_radio_params_t *atcmd_sik_get_params (void);
extern int _atcmd_sik_override_handler (char *cmd, int len);

#endif /* #ifdef CONFIG_ATCMD_SIK */

#endif /* #ifndef __NRC_ATCMD_SIK_H__ */

