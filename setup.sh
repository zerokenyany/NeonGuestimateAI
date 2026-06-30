
#!/bin/bash
# ============================================================
# Установочный скрипт для проекта "Неоновый счётчик гостей"
# ============================================================

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  🍸 Установка Guest Counter  🍸${NC}"
echo -e "${GREEN}========================================${NC}"

echo -e "${YELLOW}→ Обновление системы и установка пакетов...${NC}"
sudo apt update -qq
sudo apt install -y python3-pip python3-venv git fonts-dejavu-core

echo -e "${YELLOW}→ Создание виртуального окружения...${NC}"
python3 -m venv venv

echo -e "${YELLOW}→ Активация виртуального окружения...${NC}"
source venv/bin/activate

echo -e "${YELLOW}→ Обновление pip...${NC}"
pip install --upgrade pip -q

echo -e "${YELLOW}→ Установка зависимостей...${NC}"
pip install -r requirements.txt

echo -e "${YELLOW}→ Создание папки static...${NC}"
mkdir -p static

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}✅ Готово!${NC}"
echo -e "${GREEN}========================================${NC}"
echo -e "Запуск: ${YELLOW}source venv/bin/activate && python app.py${NC}"
echo -e "Открыть: ${GREEN}http://127.0.0.1:5000${NC}"
echo

read -p "Запустить сервер сейчас? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}→ Запуск...${NC}"
    exec python app.py
else
    echo "Позже: source venv/bin/activate && python app.py"
fi
