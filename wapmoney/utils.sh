#!/bin/bash
# Script de utilidades para gestionar WAPMoney

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}================================${NC}"
echo -e "${BLUE}   UTILIDADES WAPMONEY${NC}"
echo -e "${BLUE}================================${NC}\n"

# Función para mostrar menú
show_menu() {
    echo -e "${YELLOW}Selecciona una opción:${NC}\n"
    echo "1. Crear virtual environment"
    echo "2. Instalar dependencias"
    echo "3. Crear 50,000 usuarios de prueba"
    echo "4. Iniciar en desarrollo (Flask)"
    echo "5. Iniciar con Gunicorn (Producción)"
    echo "6. Ejecutar pruebas de carga"
    echo "7. Resetear base de datos"
    echo "8. Ver logs del servidor"
    echo "9. Instalar PostgreSQL (instrucciones)"
    echo "10. Salir"
    echo ""
    read -p "Opción (1-10): " option
}

# Función crear venv
create_venv() {
    echo -e "\n${BLUE}Creando virtual environment...${NC}"
    python -m venv venv
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Virtual environment creado${NC}"
    else
        echo -e "${RED}✗ Error creando venv${NC}"
        exit 1
    fi
}

# Función instalar dependencias
install_deps() {
    echo -e "\n${BLUE}Activando venv...${NC}"
    if [ -d "venv" ]; then
        source venv/bin/activate
        echo -e "${GREEN}✓ Venv activado${NC}"
    else
        echo -e "${RED}✗ Venv no encontrado. Ejecutar opción 1 primero${NC}"
        return
    fi
    
    echo -e "\n${BLUE}Instalando dependencias...${NC}"
    pip install -r requirements.txt
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Dependencias instaladas${NC}"
    else
        echo -e "${RED}✗ Error instalando dependencias${NC}"
    fi
}

# Función crear datos de prueba
load_test_data() {
    echo -e "\n${BLUE}Activando venv...${NC}"
    if [ -d "venv" ]; then
        source venv/bin/activate
    fi
    
    echo -e "\n${BLUE}Creando 50,000 usuarios de prueba...${NC}"
    echo -e "${YELLOW}Esto puede tomar 5-10 minutos${NC}\n"
    
    python load_test_data.py
}

# Función iniciar desarrollo
start_dev() {
    echo -e "\n${BLUE}Activando venv...${NC}"
    if [ -d "venv" ]; then
        source venv/bin/activate
    fi
    
    echo -e "\n${BLUE}Iniciando Flask en modo desarrollo...${NC}"
    echo -e "${GREEN}Acceso en http://localhost:5000${NC}\n"
    
    python app.py
}

# Función Gunicorn
start_gunicorn() {
    echo -e "\n${BLUE}Activando venv...${NC}"
    if [ -d "venv" ]; then
        source venv/bin/activate
    fi
    
    echo -e "\n${BLUE}Iniciando Gunicorn (Producción)...${NC}"
    echo -e "${YELLOW}Workers: 17"
    echo -e "Threads: 4${NC}\n"
    
    gunicorn -c gunicorn_config.py "app:create_app()"
}

# Función pruebas de carga
load_tests() {
    echo -e "\n${BLUE}Activando venv...${NC}"
    if [ -d "venv" ]; then
        source venv/bin/activate
    fi
    
    echo -e "\n${BLUE}Ejecutando pruebas de carga...${NC}\n"
    python load_test_synthetic.py
}

# Función resetear BD
reset_db() {
    read -p "¿Seguro que quieres BORRAR la base de datos? (s/N): " confirm
    if [ "$confirm" != "s" ]; then
        echo "Cancelado"
        return
    fi
    
    echo -e "${BLUE}Eliminando base de datos...${NC}"
    rm -f instance/wapmoney.db
    rm -rf instance/__pycache__
    echo -e "${GREEN}✓ BD eliminada${NC}\n"
    echo "Para crear nueva BD con datos de prueba, ejecutar opción 3"
}

# Función ver logs
view_logs() {
    echo -e "\n${BLUE}Monitoreando logs (Ctrl+C para salir)...${NC}\n"
    tail -f /var/log/wapmoney/*.log 2>/dev/null || echo "Logs no encontrados en /var/log/wapmoney/"
}

# Función PostgreSQL
postgres_instructions() {
    echo -e "\n${BLUE}===== INSTALACIÓN POSTGRESQL =====${NC}\n"
    
    echo -e "${YELLOW}En Linux (Debian/Ubuntu):${NC}"
    echo "  sudo apt-get update"
    echo "  sudo apt-get install postgresql postgresql-contrib\n"
    
    echo -e "${YELLOW}En macOS (Homebrew):${NC}"
    echo "  brew install postgresql"
    echo "  brew services start postgresql\n"
    
    echo -e "${YELLOW}En Windows:${NC}"
    echo "  - Descargar instalador: https://www.postgresql.org/download/windows/"
    echo "  - Ejecutar instalador y seguir pasos\n"
    
    echo -e "${YELLOW}Crear base de datos:${NC}"
    echo "  createdb wapmoney"
    echo "  psql wapmoney -c 'CREATE USER wapmoney_user WITH PASSWORD \"password\";'"
    echo "  psql wapmoney -c 'GRANT ALL PRIVILEGES ON DATABASE wapmoney TO wapmoney_user;'\n"
    
    echo -e "${YELLOW}Configurar en .env:${NC}"
    echo "  DATABASE_URL=postgresql://wapmoney_user:password@localhost:5432/wapmoney"
}

# Loop principal
while true; do
    show_menu
    
    case $option in
        1)
            create_venv
            ;;
        2)
            install_deps
            ;;
        3)
            load_test_data
            ;;
        4)
            start_dev
            ;;
        5)
            start_gunicorn
            ;;
        6)
            load_tests
            ;;
        7)
            reset_db
            ;;
        8)
            view_logs
            ;;
        9)
            postgres_instructions
            ;;
        10)
            echo -e "\n${GREEN}¡Hasta luego!${NC}\n"
            exit 0
            ;;
        *)
            echo -e "${RED}Opción inválida${NC}"
            ;;
    esac
    
    echo ""
done
