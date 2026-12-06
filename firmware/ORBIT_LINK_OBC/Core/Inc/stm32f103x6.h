/*
 * Compatibility header for the installed STM32F1 CMSIS package.
 *
 * CubeIDE selects STM32F103x6 for the detected low-density device, but this
 * project copy of CMSIS contains stm32f103xb.h and omits stm32f103x6.h. The
 * peripheral register definitions used by this OBC are shared. Physical
 * flash and SRAM limits are enforced by STM32F103C8TX_FLASH.ld (32 KB/10 KB).
 */
#ifndef STM32F103X6_COMPAT_H
#define STM32F103X6_COMPAT_H

#include "stm32f103xb.h"

#endif /* STM32F103X6_COMPAT_H */
