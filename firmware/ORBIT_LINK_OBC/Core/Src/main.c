/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2026 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */
/* USER CODE END Header */
/* Includes ------------------------------------------------------------------*/
#include "main.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include <stdint.h>
/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */

/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */

#define CMD_PING               0x01U
#define CMD_REQUEST_TELEMETRY  0x02U
#define CMD_SAFE_MODE          0x03U
#define CMD_NORMAL_MODE        0x04U
#define CMD_RESET              0x05U
#define PACKET_COMMAND         0x04U
#define PACKET_ACK             0x05U
#define PACKET_NACK            0x06U
#define COMMAND_RX_CAPACITY    16U
#define UART_RX_RING_SIZE      64U
/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/
I2C_HandleTypeDef hi2c1;

UART_HandleTypeDef huart1;

/* USER CODE BEGIN PV */

static volatile uint8_t uart_rx_ring[UART_RX_RING_SIZE];
static volatile uint8_t uart_rx_head = 0U;
static volatile uint8_t uart_rx_tail = 0U;
static uint8_t uart_rx_byte = 0U;
static uint8_t command_rx_buffer[COMMAND_RX_CAPACITY];
static uint8_t command_rx_count = 0U;
static uint8_t safe_mode_active = 0U;
static uint8_t telemetry_request_pending = 0U;
/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
void SystemClock_Config(void);
static void MX_GPIO_Init(void);
static void MX_I2C1_Init(void);
static void MX_USART1_UART_Init(void);
/* USER CODE BEGIN PFP */
static uint8_t MPU6050_Init(void);
static uint8_t MPU6050_ReadAndSendTelemetry(void);
static void DS18B20_Task(void);
static uint8_t INA219_Init(void);
static uint8_t INA219_Read(int16_t *voltage_x100, int16_t *current_x100);
static int16_t ReadInt16BE(const uint8_t *data);
static void WriteInt16BE(uint8_t *data, int16_t value);
static void UART_PollCommands(void);
static void CommandParserPushByte(uint8_t byte);
static void HandleCommandFrame(const uint8_t *frame, uint8_t frame_length);
static void SendCommandReply(uint8_t packet_type, uint8_t sequence,
                             uint8_t command, uint8_t error_code);
/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */
#define MPU6050_ADDR_LOW       (0x68U << 1)
#define MPU6050_ADDR_HIGH      (0x69U << 1)
#define MPU6050_REG_WHO_AM_I   0x75U
#define MPU6050_REG_PWR_MGMT_1 0x6BU
#define MPU6050_REG_GYRO_CFG   0x1BU
#define MPU6050_REG_ACCEL_CFG  0x1CU
#define MPU6050_REG_DATA_START 0x3BU
#define DS18B20_PIN            GPIO_PIN_8
#define INA219_ADDR            (0x40U << 1)
#define INA219_REG_CONFIG      0x00U
#define INA219_REG_BUS_V       0x02U
#define INA219_REG_CALIB       0x05U
#define INA219_REG_CURRENT     0x04U
#define TELEMETRY_LEN          22U
#define SENSOR_NOT_AVAILABLE   INT16_MIN

static uint16_t mpu_address = MPU6050_ADDR_LOW;
/* Diagnostic code shown as PC13 pulse groups while MPU initialization fails:
 * 1=no I2C ACK, 2=WHO_AM_I read error, 4=power/wake write error,
 * 5=range setup write error, 6=sample read error. */
static volatile uint8_t mpu_diag_code = 1U;
static uint8_t telemetry_sequence = 0U;
static uint8_t ina219_ready = 0U;
static uint8_t ds18b20_conversion_pending = 0U;
static uint32_t ds18b20_conversion_tick = 0U;
static uint32_t ds18b20_last_start_tick = 0U;
static int16_t ds18b20_temperature_x10 = SENSOR_NOT_AVAILABLE;

static void SendCommandReply(uint8_t packet_type, uint8_t sequence,
                             uint8_t command, uint8_t error_code)
{
  uint8_t packet[8];
  uint8_t payload_length = (packet_type == PACKET_ACK) ? 2U : 3U;
  packet[0] = 0xAAU;
  packet[1] = packet_type;
  packet[2] = sequence;
  packet[3] = payload_length;
  packet[4] = sequence;
  packet[5] = command;
  if (payload_length == 3U) packet[6] = error_code;

  uint8_t checksum = 0U;
  for (uint8_t i = 0U; i < (4U + payload_length); ++i)
  {
    checksum = (uint8_t)(checksum + packet[i]);
  }
  packet[4U + payload_length] = checksum;
  (void)HAL_UART_Transmit(&huart1, packet, (uint16_t)(5U + payload_length), 100U);
}

static void HandleCommandFrame(const uint8_t *frame, uint8_t frame_length)
{
  if (frame_length < 5U || frame[0] != 0xAAU || frame[1] != PACKET_COMMAND)
    return;
  if ((uint16_t)(5U + frame[3]) != frame_length) return;

  uint8_t checksum = 0U;
  for (uint8_t i = 0U; i < (uint8_t)(4U + frame[3]); ++i)
  {
    checksum = (uint8_t)(checksum + frame[i]);
  }
  if (checksum != frame[frame_length - 1U]) return;

  uint8_t sequence = frame[2];
  if (frame[3] != 1U)
  {
    SendCommandReply(PACKET_NACK, sequence, 0x00U, 0x02U);
    return;
  }

  uint8_t command = frame[4];
  switch (command)
  {
    case CMD_PING:
      break;
    case CMD_REQUEST_TELEMETRY:
      telemetry_request_pending = 1U;
      break;
    case CMD_SAFE_MODE:
      safe_mode_active = 1U;
      break;
    case CMD_NORMAL_MODE:
      safe_mode_active = 0U;
      break;
    case CMD_RESET:
      SendCommandReply(PACKET_ACK, sequence, command, 0U);
      HAL_Delay(120U); /* Let HC-05 forward the ACK before reboot. */
      NVIC_SystemReset();
      return;
      break;
    default:
      SendCommandReply(PACKET_NACK, sequence, command, 0x05U);
      return;
  }

  SendCommandReply(PACKET_ACK, sequence, command, 0U);
}

static void CommandParserPushByte(uint8_t byte)
{
  if (command_rx_count == 0U)
  {
    if (byte == 0xAAU) command_rx_buffer[command_rx_count++] = byte;
    return;
  }

  if (command_rx_count >= COMMAND_RX_CAPACITY)
  {
    command_rx_count = 0U;
    return;
  }
  command_rx_buffer[command_rx_count++] = byte;

  if (command_rx_count >= 4U)
  {
    uint16_t expected_length = (uint16_t)(5U + command_rx_buffer[3]);
    if (expected_length > COMMAND_RX_CAPACITY)
    {
      command_rx_count = 0U;
    }
    else if (command_rx_count == expected_length)
    {
      HandleCommandFrame(command_rx_buffer, command_rx_count);
      command_rx_count = 0U;
    }
  }
}

static void UART_PollCommands(void)
{
  while (uart_rx_tail != uart_rx_head)
  {
    uint8_t byte = uart_rx_ring[uart_rx_tail];
    uart_rx_tail = (uint8_t)((uart_rx_tail + 1U) & (UART_RX_RING_SIZE - 1U));
    CommandParserPushByte(byte);
  }
}

static void DelayUs(uint32_t us)
{
  uint32_t cycles = (SystemCoreClock / 1000000U) * us;
  uint32_t start = DWT->CYCCNT;
  while ((DWT->CYCCNT - start) < cycles) { }
}

static uint8_t OneWire_Reset(void)
{
  HAL_GPIO_WritePin(GPIOB, DS18B20_PIN, GPIO_PIN_SET);
  DelayUs(5U);
  HAL_GPIO_WritePin(GPIOB, DS18B20_PIN, GPIO_PIN_RESET);
  DelayUs(480U);
  HAL_GPIO_WritePin(GPIOB, DS18B20_PIN, GPIO_PIN_SET);
  DelayUs(70U);
  uint8_t present = (HAL_GPIO_ReadPin(GPIOB, DS18B20_PIN) == GPIO_PIN_RESET);
  DelayUs(410U);
  return present;
}

static void OneWire_WriteBit(uint8_t bit)
{
  HAL_GPIO_WritePin(GPIOB, DS18B20_PIN, GPIO_PIN_RESET);
  if (bit != 0U)
  {
    DelayUs(6U);
    HAL_GPIO_WritePin(GPIOB, DS18B20_PIN, GPIO_PIN_SET);
    DelayUs(64U);
  }
  else
  {
    DelayUs(60U);
    HAL_GPIO_WritePin(GPIOB, DS18B20_PIN, GPIO_PIN_SET);
    DelayUs(10U);
  }
}

static uint8_t OneWire_ReadBit(void)
{
  HAL_GPIO_WritePin(GPIOB, DS18B20_PIN, GPIO_PIN_RESET);
  DelayUs(6U);
  HAL_GPIO_WritePin(GPIOB, DS18B20_PIN, GPIO_PIN_SET);
  DelayUs(9U);
  uint8_t bit = (HAL_GPIO_ReadPin(GPIOB, DS18B20_PIN) == GPIO_PIN_SET) ? 1U : 0U;
  DelayUs(55U);
  return bit;
}

static void OneWire_WriteByte(uint8_t value)
{
  for (uint8_t i = 0U; i < 8U; ++i)
  {
    OneWire_WriteBit(value & 1U);
    value >>= 1;
  }
}

static uint8_t OneWire_ReadByte(void)
{
  uint8_t value = 0U;
  for (uint8_t i = 0U; i < 8U; ++i)
  {
    value |= (uint8_t)(OneWire_ReadBit() << i);
  }
  return value;
}

static uint8_t DS18B20_Crc8(const uint8_t *data, uint8_t length)
{
  uint8_t crc = 0U;
  for (uint8_t i = 0U; i < length; ++i)
  {
    uint8_t in = data[i];
    for (uint8_t bit = 0U; bit < 8U; ++bit)
    {
      uint8_t mix = (crc ^ in) & 1U;
      crc >>= 1;
      if (mix != 0U) crc ^= 0x8CU;
      in >>= 1;
    }
  }
  return crc;
}

static void DS18B20_Task(void)
{
  uint32_t now = HAL_GetTick();
  if (ds18b20_conversion_pending != 0U && (now - ds18b20_conversion_tick) >= 750U)
  {
    uint8_t scratchpad[9];
    if (OneWire_Reset() != 0U)
    {
      OneWire_WriteByte(0xCCU); /* Skip ROM: one sensor on the bus. */
      OneWire_WriteByte(0xBEU); /* Read scratchpad. */
      for (uint8_t i = 0U; i < 9U; ++i) scratchpad[i] = OneWire_ReadByte();
      if (DS18B20_Crc8(scratchpad, 8U) == scratchpad[8])
      {
        int16_t raw = (int16_t)(((uint16_t)scratchpad[1] << 8) | scratchpad[0]);
        ds18b20_temperature_x10 = (int16_t)(((int32_t)raw * 10) / 16);
      }
      else ds18b20_temperature_x10 = SENSOR_NOT_AVAILABLE;
    }
    else ds18b20_temperature_x10 = SENSOR_NOT_AVAILABLE;
    ds18b20_conversion_pending = 0U;
  }

  if (ds18b20_conversion_pending == 0U &&
      (ds18b20_last_start_tick == 0U || (now - ds18b20_last_start_tick) >= 1000U))
  {
    ds18b20_last_start_tick = now;
    if (OneWire_Reset() != 0U)
    {
      OneWire_WriteByte(0xCCU);
      OneWire_WriteByte(0x44U); /* Start temperature conversion. */
      ds18b20_conversion_tick = HAL_GetTick();
      ds18b20_conversion_pending = 1U;
    }
  }
}

static HAL_StatusTypeDef INA219_Write16(uint8_t reg, uint16_t value)
{
  uint8_t data[2] = {(uint8_t)(value >> 8), (uint8_t)value};
  return HAL_I2C_Mem_Write(&hi2c1, INA219_ADDR, reg, I2C_MEMADD_SIZE_8BIT,
                           data, 2U, 100U);
}

static uint8_t INA219_Read16(uint8_t reg, uint16_t *value)
{
  uint8_t data[2];
  if (HAL_I2C_Mem_Read(&hi2c1, INA219_ADDR, reg, I2C_MEMADD_SIZE_8BIT,
                       data, 2U, 100U) != HAL_OK) return 0U;
  *value = (uint16_t)(((uint16_t)data[0] << 8) | data[1]);
  return 1U;
}

static uint8_t INA219_Init(void)
{
  if (HAL_I2C_IsDeviceReady(&hi2c1, INA219_ADDR, 2U, 100U) != HAL_OK) return 0U;
  /* Assumes a 0.1-ohm shunt; common INA219 breakout value marked R100. */
  if (INA219_Write16(INA219_REG_CALIB, 4096U) != HAL_OK ||
      INA219_Write16(INA219_REG_CONFIG, 0x399FU) != HAL_OK) return 0U;
  return 1U;
}

static uint8_t INA219_Read(int16_t *voltage_x100, int16_t *current_x100)
{
  uint16_t bus_raw, current_raw;
  if (INA219_Read16(INA219_REG_BUS_V, &bus_raw) == 0U ||
      INA219_Read16(INA219_REG_CURRENT, &current_raw) == 0U) return 0U;
  uint16_t bus_code = (uint16_t)(bus_raw >> 3);
  *voltage_x100 = (int16_t)((bus_code * 2U + 2U) / 5U); /* 4 mV LSB -> centivolts */
  *current_x100 = (int16_t)(((int16_t)current_raw) / 100); /* 100 uA LSB -> 0.01 A */
  return 1U;
}

static int16_t ReadInt16BE(const uint8_t *data)
{
  return (int16_t)(((uint16_t)data[0] << 8) | data[1]);
}

static void WriteInt16BE(uint8_t *data, int16_t value)
{
  uint16_t raw = (uint16_t)value;
  data[0] = (uint8_t)(raw >> 8);
  data[1] = (uint8_t)(raw & 0xFFU);
}

static uint8_t MPU6050_Init(void)
{
  const uint16_t candidates[] = {MPU6050_ADDR_LOW, MPU6050_ADDR_HIGH};
  uint8_t who_am_i = 0U;
  uint8_t value;
  uint8_t found = 0U;

  for (uint8_t i = 0U; i < 2U; ++i)
  {
    if (HAL_I2C_IsDeviceReady(&hi2c1, candidates[i], 2U, 100U) == HAL_OK)
    {
      mpu_address = candidates[i];
      found = 1U;
      break;
    }
  }

  if (found == 0U)
  {
    mpu_diag_code = 1U;
    return 0U;
  }

  if (HAL_I2C_Mem_Read(&hi2c1, mpu_address, MPU6050_REG_WHO_AM_I,
                       I2C_MEMADD_SIZE_8BIT, &who_am_i, 1U, 100U) != HAL_OK)
  {
    mpu_diag_code = 2U;
    return 0U;
  }
  /* Some MPU6050-compatible GY-521 clones return a non-0x68 identity value.
   * The bus ACK and successful register read are enough to try the common
   * MPU6050 register map; later config/sample I/O still determines readiness. */

  value = 0x00U; /* Wake the device; default ranges are +/-2 g and +/-250 deg/s. */
  if (HAL_I2C_Mem_Write(&hi2c1, mpu_address, MPU6050_REG_PWR_MGMT_1,
                        I2C_MEMADD_SIZE_8BIT, &value, 1U, 100U) != HAL_OK)
  {
    mpu_diag_code = 4U;
    return 0U;
  }
  HAL_Delay(100U);

  if (HAL_I2C_Mem_Write(&hi2c1, mpu_address, MPU6050_REG_ACCEL_CFG,
                        I2C_MEMADD_SIZE_8BIT, &value, 1U, 100U) != HAL_OK ||
      HAL_I2C_Mem_Write(&hi2c1, mpu_address, MPU6050_REG_GYRO_CFG,
                        I2C_MEMADD_SIZE_8BIT, &value, 1U, 100U) != HAL_OK)
  {
    mpu_diag_code = 5U;
    return 0U;
  }

  mpu_diag_code = 0U;
  return 1U;
}

static uint8_t MPU6050_ReadAndSendTelemetry(void)
{
  uint8_t raw_data[14];
  uint8_t payload[TELEMETRY_LEN];
  uint8_t packet[5U + TELEMETRY_LEN];
  int16_t values[11];

  if (HAL_I2C_Mem_Read(&hi2c1, mpu_address, MPU6050_REG_DATA_START,
                       I2C_MEMADD_SIZE_8BIT, raw_data, sizeof(raw_data), 100U) != HAL_OK)
  {
    mpu_diag_code = 6U;
    return 0U;
  }

  int16_t ax_raw = ReadInt16BE(&raw_data[0]);
  int16_t ay_raw = ReadInt16BE(&raw_data[2]);
  int16_t az_raw = ReadInt16BE(&raw_data[4]);
  int16_t gx_raw = ReadInt16BE(&raw_data[8]);
  int16_t gy_raw = ReadInt16BE(&raw_data[10]);
  int16_t gz_raw = ReadInt16BE(&raw_data[12]);

  /* Dashboard layout: temp x10, humidity, pressure, bus V x100,
     current A x100, accel axes x100 g, gyro axes x100 deg/s. */
  values[0] = ds18b20_temperature_x10;
  values[1] = SENSOR_NOT_AVAILABLE;
  values[2] = SENSOR_NOT_AVAILABLE;
  values[3] = SENSOR_NOT_AVAILABLE;
  values[4] = SENSOR_NOT_AVAILABLE;
  if (ina219_ready != 0U && INA219_Read(&values[3], &values[4]) == 0U)
  {
    ina219_ready = 0U;
  }
  values[5] = (int16_t)(((int32_t)ax_raw * 100) / 16384);
  values[6] = (int16_t)(((int32_t)ay_raw * 100) / 16384);
  values[7] = (int16_t)(((int32_t)az_raw * 100) / 16384);
  values[8] = (int16_t)(((int32_t)gx_raw * 100) / 131);
  values[9] = (int16_t)(((int32_t)gy_raw * 100) / 131);
  values[10] = (int16_t)(((int32_t)gz_raw * 100) / 131);

  for (uint8_t i = 0U; i < 11U; ++i)
  {
    WriteInt16BE(&payload[i * 2U], values[i]);
  }

  packet[0] = 0xAAU;
  packet[1] = 0x03U; /* TELEMETRY */
  packet[2] = telemetry_sequence++;
  packet[3] = TELEMETRY_LEN;
  for (uint8_t i = 0U; i < TELEMETRY_LEN; ++i)
  {
    packet[4U + i] = payload[i];
  }

  uint8_t checksum = 0U;
  for (uint8_t i = 0U; i < (4U + TELEMETRY_LEN); ++i)
  {
    checksum = (uint8_t)(checksum + packet[i]);
  }
  packet[4U + TELEMETRY_LEN] = checksum;

  return (HAL_UART_Transmit(&huart1, packet, sizeof(packet), 100U) == HAL_OK) ? 1U : 0U;
}
/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{

  /* USER CODE BEGIN 1 */

  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* Configure the system clock */
  SystemClock_Config();

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_I2C1_Init();
  MX_USART1_UART_Init();
  /* USER CODE BEGIN 2 */
  if (HAL_UART_Receive_IT(&huart1, &uart_rx_byte, 1U) != HAL_OK)
  {
    Error_Handler();
  }
  CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
  DWT->CYCCNT = 0U;
  DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
  uint8_t mpu_ready = MPU6050_Init();
  ina219_ready = INA219_Init();
  uint32_t last_sample_tick = HAL_GetTick();
  uint32_t last_retry_tick = last_sample_tick;
  uint32_t last_led_tick = last_sample_tick;
  uint32_t diag_gap_until = last_sample_tick;
  uint8_t diag_led_on = 0U;
  uint8_t diag_pulses_sent = 0U;
  HAL_GPIO_WritePin(GPIOC, GPIO_PIN_13, mpu_ready ? GPIO_PIN_RESET : GPIO_PIN_SET);
  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
    UART_PollCommands();
    uint32_t now = HAL_GetTick();

    if (mpu_ready == 0U)
    {
      if ((diag_pulses_sent == 0U && diag_led_on == 0U && now < diag_gap_until))
      {
        /* Pause between diagnostic pulse groups. */
      }
      else if ((now - last_led_tick) >= (diag_led_on ? 120U : 220U))
      {
        last_led_tick = now;
        if (diag_led_on == 0U)
        {
          HAL_GPIO_WritePin(GPIOC, GPIO_PIN_13, GPIO_PIN_RESET); /* LED on */
          diag_led_on = 1U;
        }
        else
        {
          HAL_GPIO_WritePin(GPIOC, GPIO_PIN_13, GPIO_PIN_SET); /* LED off */
          diag_led_on = 0U;
          diag_pulses_sent++;
          if (diag_pulses_sent >= mpu_diag_code)
          {
            diag_pulses_sent = 0U;
            diag_gap_until = now + 900U;
          }
        }
      }
      if ((now - last_retry_tick) >= 1000U)
      {
        mpu_ready = MPU6050_Init();
        last_retry_tick = now;
        if (mpu_ready != 0U)
        {
          diag_pulses_sent = 0U;
          diag_led_on = 0U;
          HAL_GPIO_WritePin(GPIOC, GPIO_PIN_13, GPIO_PIN_RESET);
          last_sample_tick = now;
        }
      }
    }
    else if (telemetry_request_pending != 0U ||
             (now - last_sample_tick) >= (safe_mode_active ? 1000U : 250U))
    {
      telemetry_request_pending = 0U;
      DS18B20_Task();
      if (ina219_ready == 0U && (now - last_retry_tick) >= 1000U)
      {
        ina219_ready = INA219_Init();
        last_retry_tick = now;
      }
      if (MPU6050_ReadAndSendTelemetry() == 0U)
      {
        mpu_ready = 0U;
        HAL_GPIO_WritePin(GPIOC, GPIO_PIN_13, GPIO_PIN_SET);
        last_retry_tick = now;
      }
      last_sample_tick = now;
    }
  }
    /* USER CODE END 3 */
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

  /** Initializes the RCC Oscillators according to the specified parameters
  * in the RCC_OscInitTypeDef structure.
  */
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSE;
  RCC_OscInitStruct.HSEState = RCC_HSE_ON;
  RCC_OscInitStruct.HSEPredivValue = RCC_HSE_PREDIV_DIV1;
  RCC_OscInitStruct.HSIState = RCC_HSI_ON;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
  RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSE;
  RCC_OscInitStruct.PLL.PLLMUL = RCC_PLL_MUL9;
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the CPU, AHB and APB buses clocks
  */
  RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK
                              |RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2;
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV2;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV1;

  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_2) != HAL_OK)
  {
    Error_Handler();
  }
}

/**
  * @brief I2C1 Initialization Function
  * @param None
  * @retval None
  */
static void MX_I2C1_Init(void)
{

  /* USER CODE BEGIN I2C1_Init 0 */

  /* USER CODE END I2C1_Init 0 */

  /* USER CODE BEGIN I2C1_Init 1 */

  /* USER CODE END I2C1_Init 1 */
  hi2c1.Instance = I2C1;
  hi2c1.Init.ClockSpeed = 100000;
  hi2c1.Init.DutyCycle = I2C_DUTYCYCLE_2;
  hi2c1.Init.OwnAddress1 = 0;
  hi2c1.Init.AddressingMode = I2C_ADDRESSINGMODE_7BIT;
  hi2c1.Init.DualAddressMode = I2C_DUALADDRESS_DISABLE;
  hi2c1.Init.OwnAddress2 = 0;
  hi2c1.Init.GeneralCallMode = I2C_GENERALCALL_DISABLE;
  hi2c1.Init.NoStretchMode = I2C_NOSTRETCH_DISABLE;
  if (HAL_I2C_Init(&hi2c1) != HAL_OK)
  {
    Error_Handler();
  }
  /* USER CODE BEGIN I2C1_Init 2 */

  /* USER CODE END I2C1_Init 2 */

}

/**
  * @brief USART1 Initialization Function
  * @param None
  * @retval None
  */
static void MX_USART1_UART_Init(void)
{

  /* USER CODE BEGIN USART1_Init 0 */

  /* USER CODE END USART1_Init 0 */

  /* USER CODE BEGIN USART1_Init 1 */

  /* USER CODE END USART1_Init 1 */
  huart1.Instance = USART1;
  huart1.Init.BaudRate = 9600;
  huart1.Init.WordLength = UART_WORDLENGTH_8B;
  huart1.Init.StopBits = UART_STOPBITS_1;
  huart1.Init.Parity = UART_PARITY_NONE;
  huart1.Init.Mode = UART_MODE_TX_RX;
  huart1.Init.HwFlowCtl = UART_HWCONTROL_NONE;
  huart1.Init.OverSampling = UART_OVERSAMPLING_16;
  if (HAL_UART_Init(&huart1) != HAL_OK)
  {
    Error_Handler();
  }
  /* USER CODE BEGIN USART1_Init 2 */

  /* USER CODE END USART1_Init 2 */

}

/**
  * @brief GPIO Initialization Function
  * @param None
  * @retval None
  */
static void MX_GPIO_Init(void)
{
  GPIO_InitTypeDef GPIO_InitStruct = {0};
  /* USER CODE BEGIN MX_GPIO_Init_1 */

  /* USER CODE END MX_GPIO_Init_1 */

  /* GPIO Ports Clock Enable */
  __HAL_RCC_GPIOC_CLK_ENABLE();
  __HAL_RCC_GPIOD_CLK_ENABLE();
  __HAL_RCC_GPIOA_CLK_ENABLE();
  __HAL_RCC_GPIOB_CLK_ENABLE();

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(GPIOC, GPIO_PIN_13, GPIO_PIN_SET);

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(GPIOA, GPIO_PIN_1, GPIO_PIN_RESET);

  /*Configure GPIO pin : PC13 */
  GPIO_InitStruct.Pin = GPIO_PIN_13;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(GPIOC, &GPIO_InitStruct);

  /* DS18B20 1-Wire data: open-drain PB8 with external 4.7k pull-up to 3V3. */
  GPIO_InitStruct.Pin = DS18B20_PIN;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_OD;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_HIGH;
  HAL_GPIO_Init(GPIOB, &GPIO_InitStruct);
  HAL_GPIO_WritePin(GPIOB, DS18B20_PIN, GPIO_PIN_SET);

  /*Configure GPIO pin : PA1 */
  GPIO_InitStruct.Pin = GPIO_PIN_1;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(GPIOA, &GPIO_InitStruct);

  /* USER CODE BEGIN MX_GPIO_Init_2 */

  /* USER CODE END MX_GPIO_Init_2 */
}

/* USER CODE BEGIN 4 */

void USART1_IRQHandler(void)
{
  HAL_UART_IRQHandler(&huart1);
}

void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart)
{
  if (huart->Instance == USART1)
  {
    uint8_t next = (uint8_t)((uart_rx_head + 1U) & (UART_RX_RING_SIZE - 1U));
    if (next != uart_rx_tail)
    {
      uart_rx_ring[uart_rx_head] = uart_rx_byte;
      uart_rx_head = next;
    }
    (void)HAL_UART_Receive_IT(huart, &uart_rx_byte, 1U);
  }
}

void HAL_UART_ErrorCallback(UART_HandleTypeDef *huart)
{
  if (huart->Instance == USART1)
  {
    __HAL_UART_CLEAR_OREFLAG(huart);
    (void)HAL_UART_Receive_IT(huart, &uart_rx_byte, 1U);
  }
}

/* USER CODE END 4 */

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  /* USER CODE BEGIN Error_Handler_Debug */
  /* User can add his own implementation to report the HAL error return state */
  __disable_irq();
  while (1)
  {
  }
  /* USER CODE END Error_Handler_Debug */
}
#ifdef USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
  /* User can add his own implementation to report the file name and line number,
     ex: printf("Wrong parameters value: file %s on line %d\r\n", file, line) */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
