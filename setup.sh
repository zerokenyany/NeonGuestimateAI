#!/bin/bash
# ============================================================
# Установочный скрипт для проекта "Неоновый счётчик гостей"
# Предназначен для Ubuntu 22.04 (и совместимых)
# ============================================================

set -e  # Прерывать выполнение при ошибке

# Цвета для вывода
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  🍸 Установка Guest Counter  🍸${NC}"
echo -e "${GREEN}========================================${NC}"

# 1. Проверка версии Python
echo -e "${YELLOW}→ Проверка Python...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Python3 не найден. Установите python3.${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
if [[ "$(echo "$PYTHON_VERSION < 3.8" | bc)" -eq 1 ]]; then
    echo -e "${RED}Требуется Python 3.8 или выше. Текущая версия: $PYTHON_VERSION${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Python $PYTHON_VERSION найден${NC}"

# 2. Обновление системы и установка системных пакетов
echo -e "${YELLOW}→ Обновление списка пакетов...${NC}"
sudo apt update -qq

echo -e "${YELLOW}→ Установка системных зависимостей...${NC}"
sudo apt install -y python3-pip python3-venv git fonts-dejavu-core

# 3. Создание виртуального окружения (если его нет)
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}→ Создание виртуального окружения...${NC}"
    python3 -m venv venv
else
    echo -e "${YELLOW}→ Виртуальное окружение уже существует, обновляем...${NC}"
fi

# 4. Активация виртуального окружения
echo -e "${YELLOW}→ Активация виртуального окружения...${NC}"
source venv/bin/activate

# 5. Обновление pip и установка зависимостей
echo -e "${YELLOW}→ Обновление pip...${NC}"
pip install --upgrade pip -q

if [ -f "requirements.txt" ]; then
    echo -e "${YELLOW}→ Установка Python-пакетов из requirements.txt...${NC}"
    pip install -r requirements.txt
else
    echo -e "${RED}Файл requirements.txt не найден.${NC}"
    exit 1
fi

# 6. Создание папки static (если отсутствует)
if [ ! -d "static" ]; then
    echo -e "${YELLOW}→ Создание папки static...${NC}"
    mkdir -p static
fi

# 7. Проверка наличия файлов шаблонов
if [ ! -f "templates/index.html" ]; then
    echo -e "${RED}Шаблон templates/index.html не найден.${NC}"
    exit 1
fi

# 8. Запуск приложения
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}✅ Установка завершена успешно!${NC}"
echo -e "${GREEN}========================================${NC}"
echo -e "Теперь можно запустить приложение командой:"
echo -e "  ${YELLOW}source venv/bin/activate && python app.py${NC}"
echo -e "Или выполните скрипт ещё раз для переустановки."
echo -e "Откройте браузер по адресу: ${GREEN}http://127.0.0.1:5000${NC}"
echo

# Автоматически запускаем сервер (если пользователь согласится)
read -p "Запустить сервер сейчас? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}→ Запуск сервера...${NC}"
    exec python app.py
else
    echo "Для запуска позже выполните: source venv/bin/activate && python app.py"
fi
