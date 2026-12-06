/* ORBIT LINK - STM32F103C8T6 Blue Pill firmware
 *
 * Hardware:
 *   DS18B20 DATA -> PA1, with 4.7k pull-up to 3.3V
 *   MPU6050 SDA  -> PB7, SCL -> PB6, AD0 -> GND (I2C address 0x68)
 *   HC-05 TXD    -> PA10 (USART1 RX)
 *   HC-05 RXD    <- PA9  (USART1 TX; ensure 3.3V-safe logic)
 *   Blue Pill LED -> PC13 (active-low)
 *
 * No INA219 is used. No voltage/current values are sent.
 *
 * CubeIDE/HAL configuration:
 *   STM32F103C8T6, HSE 8MHz, PLL x9, SYSCLK 72MHz
 *   I2C1 100kHz, USART1 asynchronous 9600 8-N-1
 *   PA1 is reserved for software OneWire; PC13 output
 *   SYS Debug = Serial Wire
 *
 * ORBIT LINK hardware telemetry frame (19 bytes):
 *   AA | 03 | sequence | 0E | payload[14] | checksum
 *   payload: 7 signed int16 big-endian values:
 *     temperature_C*10,
 *     accel_X_g*100, accel_Y_g*100, accel_Z_g*100,
 *     gyro_X_dps*100, gyro_Y_dps*100, gyro_Z_dps*100
 *   checksum = sum of preceding 18 bytes modulo 256.
 */

#include "main.h"
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

I2C_HandleTypeDef hi2c1;
UART_HandleTypeDef huart1;

#define DS_PORT GPIOA
#define DS_PIN  GPIO_PIN_1
#define MPU_ADDR (0x68U << 1)
#define I2C_TIMEOUT 100U
#define UART_TIMEOUT 100U
#define TELEMETRY_INTERVAL_MS 1000U

void SystemClock_Config(void);
static void MX_GPIO_Init(void);
static void MX_I2C1_Init(void);
static void MX_USART1_UART_Init(void);
void Error_Handler(void);

static void dwt_init(void);
static void delay_us(uint32_t us);
static void led(bool on);
static void ds_output(void);
static void ds_input(void);
static bool ds_reset(void);
static void ds_write_bit(uint8_t bit);
static uint8_t ds_read_bit(void);
static void ds_write_byte(uint8_t value);
static uint8_t ds_read_byte(void);
static uint8_t ds_crc8(const uint8_t *data, uint8_t len);
static bool ds_read_temperature(float *temp);
static bool mpu_write(uint8_t reg, uint8_t value);
static bool mpu_init(void);
static bool mpu_read(float a[3], float g[3]);
static int16_t scale_i16(float value, float scale);
static void put_i16_be(uint8_t *p, int16_t value);
static bool send_telemetry(float temp, const float a[3], const float g[3]);

int main(void)
{
    HAL_Init();
    SystemClock_Config();
    MX_GPIO_Init();
    MX_I2C1_Init();
    MX_USART1_UART_Init();
    dwt_init();
    HAL_Delay(100);

    if (!mpu_init()) {
        while (1) {
            led(true); HAL_Delay(150);
            led(false); HAL_Delay(350);
        }
    }

    while (1) {
        float temperature = 0.0f;
        float accel[3] = {0};
        float gyro[3] = {0};

        bool temp_ok = ds_read_temperature(&temperature);
        bool mpu_ok = mpu_read(accel, gyro);

        /* Never fabricate missing sensor readings. */
        if (temp_ok && mpu_ok) {
            if (send_telemetry(temperature, accel, gyro)) {
                led(true);
                HAL_Delay(40);
                led(false);
            }
        } else {
            led(true);
            HAL_Delay(100);
            led(false);
        }

        HAL_Delay(TELEMETRY_INTERVAL_MS);
    }
}

/* ---------- DWT microsecond delay ---------- */
static void dwt_init(void)
{
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
}

static void delay_us(uint32_t us)
{
    uint32_t start = DWT->CYCCNT;
    uint32_t ticks = us * (HAL_RCC_GetHCLKFreq() / 1000000U);
    while ((DWT->CYCCNT - start) < ticks) { }
}

/* ---------- Onboard LED (active-low) ---------- */
static void led(bool on)
{
    HAL_GPIO_WritePin(GPIOC, GPIO_PIN_13,
                      on ? GPIO_PIN_RESET : GPIO_PIN_SET);
}

/* ---------- DS18B20 OneWire on PA1 ---------- */
static void ds_output(void)
{
    GPIO_InitTypeDef s = {0};
    s.Pin = DS_PIN;
    s.Mode = GPIO_MODE_OUTPUT_OD;
    s.Pull = GPIO_NOPULL;
    s.Speed = GPIO_SPEED_FREQ_HIGH;
    HAL_GPIO_Init(DS_PORT, &s);
}

static void ds_input(void)
{
    GPIO_InitTypeDef s = {0};
    s.Pin = DS_PIN;
    s.Mode = GPIO_MODE_INPUT;
    s.Pull = GPIO_NOPULL;
    HAL_GPIO_Init(DS_PORT, &s);
}

static bool ds_reset(void)
{
    ds_output();
    HAL_GPIO_WritePin(DS_PORT, DS_PIN, GPIO_PIN_RESET);
    delay_us(480);
    ds_input();
    delay_us(70);
    bool present = (HAL_GPIO_ReadPin(DS_PORT, DS_PIN) == GPIO_PIN_RESET);
    delay_us(410);
    return present;
}

static void ds_write_bit(uint8_t bit)
{
    ds_output();
    HAL_GPIO_WritePin(DS_PORT, DS_PIN, GPIO_PIN_RESET);
    if (bit) {
        delay_us(6);
        ds_input();
        delay_us(64);
    } else {
        delay_us(60);
        ds_input();
        delay_us(10);
    }
}

static uint8_t ds_read_bit(void)
{
    ds_output();
    HAL_GPIO_WritePin(DS_PORT, DS_PIN, GPIO_PIN_RESET);
    delay_us(3);
    ds_input();
    delay_us(10);
    uint8_t bit = (HAL_GPIO_ReadPin(DS_PORT, DS_PIN) == GPIO_PIN_SET);
    delay_us(53);
    return bit;
}

static void ds_write_byte(uint8_t value)
{
    for (uint8_t i = 0; i < 8; i++) {
        ds_write_bit(value & 1U);
        value >>= 1;
    }
}

static uint8_t ds_read_byte(void)
{
    uint8_t value = 0;
    for (uint8_t i = 0; i < 8; i++) {
        value >>= 1;
        if (ds_read_bit()) value |= 0x80U;
    }
    return value;
}

static uint8_t ds_crc8(const uint8_t *data, uint8_t len)
{
    uint8_t crc = 0;
    for (uint8_t i = 0; i < len; i++) {
        uint8_t in = data[i];
        for (uint8_t j = 0; j < 8; j++) {
            uint8_t mix = (crc ^ in) & 1U;
            crc >>= 1;
            if (mix) crc ^= 0x8CU;
            in >>= 1;
        }
    }
    return crc;
}

static bool ds_read_temperature(float *temp)
{
    uint8_t sp[9];

    if (!ds_reset()) return false;
    ds_write_byte(0xCC); /* Skip ROM: one DS18B20 on bus */
    ds_write_byte(0x44); /* Start temperature conversion */
    HAL_Delay(750);      /* 12-bit conversion maximum */

    if (!ds_reset()) return false;
    ds_write_byte(0xCC);
    ds_write_byte(0xBE); /* Read scratchpad */
    for (uint8_t i = 0; i < 9; i++) sp[i] = ds_read_byte();

    if (ds_crc8(sp, 8) != sp[8]) return false;

    int16_t raw = (int16_t)(((uint16_t)sp[1] << 8) | sp[0]);
    *temp = (float)raw / 16.0f;
    return (*temp >= -55.0f && *temp <= 125.0f);
}

/* ---------- MPU6050 ---------- */
static bool mpu_write(uint8_t reg, uint8_t value)
{
    return HAL_I2C_Mem_Write(&hi2c1, MPU_ADDR, reg,
        I2C_MEMADD_SIZE_8BIT, &value, 1, I2C_TIMEOUT) == HAL_OK;
}

static bool mpu_init(void)
{
    uint8_t who = 0;
    if (HAL_I2C_IsDeviceReady(&hi2c1, MPU_ADDR, 3, I2C_TIMEOUT) != HAL_OK)
        return false;

    if (HAL_I2C_Mem_Read(&hi2c1, MPU_ADDR, 0x75, I2C_MEMADD_SIZE_8BIT,
                         &who, 1, I2C_TIMEOUT) != HAL_OK) return false;
    if ((who & 0x7EU) != 0x68U) return false;

    if (!mpu_write(0x6B, 0x00)) return false; /* Wake up */
    HAL_Delay(100);
    if (!mpu_write(0x1A, 0x03)) return false; /* DLPF */
    if (!mpu_write(0x19, 0x07)) return false; /* Sample divider */
    if (!mpu_write(0x1C, 0x00)) return false; /* +/-2g */
    if (!mpu_write(0x1B, 0x00)) return false; /* +/-250 dps */
    return true;
}

static bool mpu_read(float a[3], float g[3])
{
    uint8_t raw[14];
    if (HAL_I2C_Mem_Read(&hi2c1, MPU_ADDR, 0x3B,
        I2C_MEMADD_SIZE_8BIT, raw, sizeof(raw), I2C_TIMEOUT) != HAL_OK)
        return false;

    int16_t ax = (int16_t)(((uint16_t)raw[0] << 8) | raw[1]);
    int16_t ay = (int16_t)(((uint16_t)raw[2] << 8) | raw[3]);
    int16_t az = (int16_t)(((uint16_t)raw[4] << 8) | raw[5]);
    int16_t gx = (int16_t)(((uint16_t)raw[8] << 8) | raw[9]);
    int16_t gy = (int16_t)(((uint16_t)raw[10] << 8) | raw[11]);
    int16_t gz = (int16_t)(((uint16_t)raw[12] << 8) | raw[13]);

    a[0] = (float)ax / 16384.0f;
    a[1] = (float)ay / 16384.0f;
    a[2] = (float)az / 16384.0f;
    g[0] = (float)gx / 131.0f;
    g[1] = (float)gy / 131.0f;
    g[2] = (float)gz / 131.0f;
    return true;
}

/* ---------- ORBIT LINK packet encoding ---------- */
static int16_t scale_i16(float value, float scale)
{
    float x = value * scale;
    if (x > 32767.0f) x = 32767.0f;
    if (x < -32768.0f) x = -32768.0f;
    return (int16_t)lroundf(x);
}

static void put_i16_be(uint8_t *p, int16_t value)
{
    uint16_t u = (uint16_t)value;
    p[0] = (uint8_t)(u >> 8);
    p[1] = (uint8_t)u;
}

static bool send_telemetry(float temp, const float a[3], const float g[3])
{
    static uint8_t sequence = 0;
    uint8_t frame[19] = {0};

    frame[0] = 0xAA;
    frame[1] = 0x03; /* TELEMETRY */
    frame[2] = sequence++;
    frame[3] = 14;   /* Seven int16 values */

    put_i16_be(&frame[4],  scale_i16(temp, 10.0f));
    put_i16_be(&frame[6],  scale_i16(a[0], 100.0f));
    put_i16_be(&frame[8],  scale_i16(a[1], 100.0f));
    put_i16_be(&frame[10], scale_i16(a[2], 100.0f));
    put_i16_be(&frame[12], scale_i16(g[0], 100.0f));
    put_i16_be(&frame[14], scale_i16(g[1], 100.0f));
    put_i16_be(&frame[16], scale_i16(g[2], 100.0f));

    uint8_t checksum = 0;
    for (uint8_t i = 0; i < 18; i++) checksum += frame[i];
    frame[18] = checksum;

    return HAL_UART_Transmit(&huart1, frame, sizeof(frame),
                             UART_TIMEOUT) == HAL_OK;
}

/* ---------- STM32 peripheral initialization ---------- */
static void MX_I2C1_Init(void)
{
    hi2c1.Instance = I2C1;
    hi2c1.Init.ClockSpeed = 100000;
    hi2c1.Init.DutyCycle = I2C_DUTYCYCLE_2;
    hi2c1.Init.OwnAddress1 = 0;
    hi2c1.Init.AddressingMode = I2C_ADDRESSINGMODE_7BIT;
    hi2c1.Init.DualAddressMode = I2C_DUALADDRESS_DISABLE;
    hi2c1.Init.OwnAddress2 = 0;
    hi2c1.Init.GeneralCallMode = I2C_GENERALCALL_DISABLE;
    hi2c1.Init.NoStretchMode = I2C_NOSTRETCH_DISABLE;
    if (HAL_I2C_Init(&hi2c1) != HAL_OK) Error_Handler();
}

static void MX_USART1_UART_Init(void)
{
    huart1.Instance = USART1;
    huart1.Init.BaudRate = 9600;
    huart1.Init.WordLength = UART_WORDLENGTH_8B;
    huart1.Init.StopBits = UART_STOPBITS_1;
    huart1.Init.Parity = UART_PARITY_NONE;
    huart1.Init.Mode = UART_MODE_TX_RX;
    huart1.Init.HwFlowCtl = UART_HWCONTROL_NONE;
    huart1.Init.OverSampling = UART_OVERSAMPLING_16;
    if (HAL_UART_Init(&huart1) != HAL_OK) Error_Handler();
}

static void MX_GPIO_Init(void)
{
    GPIO_InitTypeDef s = {0};
    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_GPIOB_CLK_ENABLE();
    __HAL_RCC_GPIOC_CLK_ENABLE();
    __HAL_RCC_AFIO_CLK_ENABLE();

    HAL_GPIO_WritePin(GPIOC, GPIO_PIN_13, GPIO_PIN_SET);
    s.Pin = GPIO_PIN_13;
    s.Mode = GPIO_MODE_OUTPUT_PP;
    s.Pull = GPIO_NOPULL;
    s.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOC, &s);

    ds_input();
    __HAL_AFIO_REMAP_SWJ_NOJTAG(); /* retain SWD, disable JTAG */
}

void SystemClock_Config(void)
{
    RCC_OscInitTypeDef osc = {0};
    RCC_ClkInitTypeDef clk = {0};

    __HAL_RCC_PWR_CLK_ENABLE();
    osc.OscillatorType = RCC_OSCILLATORTYPE_HSE;
    osc.HSEState = RCC_HSE_ON;
    osc.HSEPredivValue = RCC_HSE_PREDIV_DIV1;
    osc.HSIState = RCC_HSI_ON;
    osc.PLL.PLLState = RCC_PLL_ON;
    osc.PLL.PLLSource = RCC_PLLSOURCE_HSE;
    osc.PLL.PLLMUL = RCC_PLL_MUL9;
    if (HAL_RCC_OscConfig(&osc) != HAL_OK) Error_Handler();

    clk.ClockType = RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK |
                    RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2;
    clk.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
    clk.AHBCLKDivider = RCC_SYSCLK_DIV1;
    clk.APB1CLKDivider = RCC_HCLK_DIV2;
    clk.APB2CLKDivider = RCC_HCLK_DIV1;
    if (HAL_RCC_ClockConfig(&clk, FLASH_LATENCY_2) != HAL_OK)
        Error_Handler();
}

void Error_Handler(void)
{
    __disable_irq();
    while (1) {
        HAL_GPIO_TogglePin(GPIOC, GPIO_PIN_13);
        HAL_Delay(150);
    }
}
