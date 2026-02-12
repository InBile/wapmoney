"""
Script de pruebas de carga sintéticas.
Simula múltiples usuarios concurrentes con transacciones reales.
"""
import requests
import time
import random
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin

BASE_URL = "http://localhost:5000"
USERS_COUNT = 100  # Cambiar a 500, 1000, etc. para pruebas más intensas


class WAPMoneyLoadTest:
    def __init__(self, base_url=BASE_URL):
        self.base_url = base_url
        self.session = requests.Session()
        self.results = {
            'success': 0,
            'failed': 0,
            'total_time': 0,
            'errors': []
        }
        self.lock = threading.Lock()
    
    def register_user(self, phone, email, password):
        """Registrar un nuevo usuario."""
        try:
            url = urljoin(self.base_url, "/register/user")
            data = {
                'phone': phone,
                'email': email,
                'password': password
            }
            start = time.time()
            response = self.session.post(url, data=data, timeout=10)
            elapsed = time.time() - start
            
            self._record_result(response.status_code < 400, elapsed, f"register {phone}")
            return response.status_code < 400
        except Exception as e:
            self._record_error(f"register_user: {str(e)}")
            return False
    
    def login_user(self, phone, password):
        """Iniciar sesión como usuario."""
        try:
            url = urljoin(self.base_url, "/login/user")
            data = {
                'phone': phone,
                'password': password
            }
            start = time.time()
            response = self.session.post(url, data=data, timeout=10)
            elapsed = time.time() - start
            
            self._record_result(response.status_code < 400, elapsed, f"login {phone}")
            return response.status_code < 400
        except Exception as e:
            self._record_error(f"login_user: {str(e)}")
            return False
    
    def view_dashboard(self):
        """Ver dashboard."""
        try:
            url = urljoin(self.base_url, "/dashboard")
            start = time.time()
            response = self.session.get(url, timeout=10)
            elapsed = time.time() - start
            
            self._record_result(response.status_code < 400, elapsed, "dashboard")
            return response.status_code < 400
        except Exception as e:
            self._record_error(f"view_dashboard: {str(e)}")
            return False
    
    def send_money(self, amount=1000):
        """Simular envío de dinero."""
        try:
            # Primero obtener usuario aleatorio para enviar
            url = urljoin(self.base_url, "/send")
            start = time.time()
            response = self.session.get(url, timeout=10)
            elapsed = time.time() - start
            
            self._record_result(response.status_code < 400, elapsed, f"send_money_page")
            return response.status_code < 400
        except Exception as e:
            self._record_error(f"send_money: {str(e)}")
            return False
    
    def user_workflow(self, user_num):
        """Workflow completo de un usuario."""
        phone = f"+237690{user_num:06d}"
        email = f"load_test_{user_num}@test.local"
        password = "password123"
        
        print(f"  [User {user_num}] Iniciando workflow...")
        
        # Registro
        if not self.register_user(phone, email, password):
            print(f"    ✗ Fallo registro")
            return False
        
        time.sleep(0.1)  # Pequeña pausa
        
        # Login
        if not self.login_user(phone, password):
            print(f"    ✗ Fallo login")
            return False
        
        time.sleep(0.1)
        
        # Ver dashboard
        if not self.view_dashboard():
            print(f"    ✗ Fallo dashboard")
            return False
        
        time.sleep(0.1)
        
        # Enviar dinero
        if not self.send_money():
            print(f"    ✗ Fallo send")
            return False
        
        print(f"  [User {user_num}] ✓ Workflow completado")
        return True
    
    def _record_result(self, success, elapsed, action):
        """Registrar resultado de una operación."""
        with self.lock:
            if success:
                self.results['success'] += 1
            else:
                self.results['failed'] += 1
            self.results['total_time'] += elapsed
    
    def _record_error(self, error):
        """Registrar error."""
        with self.lock:
            self.results['failed'] += 1
            self.results['errors'].append(error)
    
    def run_load_test(self, num_users=USERS_COUNT, workers=10):
        """Ejecutar prueba de carga con múltiples usuarios en paralelo."""
        print(f"\n{'='*60}")
        print(f"  PRUEBA DE CARGA - {num_users} USUARIOS CONCURRENTES")
        print(f"{'='*60}\n")
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [
                executor.submit(self.user_workflow, i)
                for i in range(1, num_users + 1)
            ]
            
            completed = 0
            for future in as_completed(futures):
                try:
                    future.result()
                    completed += 1
                    if completed % 10 == 0:
                        print(f"  [{completed}/{num_users}] Usuarios completados...")
                except Exception as e:
                    print(f"  ✗ Error: {str(e)}")
                    self._record_error(str(e))
        
        total_time = time.time() - start_time
        
        # Mostrar resultados
        self._print_results(total_time)
    
    def _print_results(self, total_time):
        """Mostrar resultados de la prueba."""
        success_rate = (
            self.results['success'] / 
            (self.results['success'] + self.results['failed'])
            * 100 if (self.results['success'] + self.results['failed']) > 0 
            else 0
        )
        
        avg_response = (
            self.results['total_time'] / self.results['success']
            if self.results['success'] > 0 else 0
        )
        
        print(f"\n{'='*60}")
        print(f"  RESULTADOS")
        print(f"{'='*60}")
        print(f"  Tiempo total: {total_time:.2f}s")
        print(f"  Operaciones exitosas: {self.results['success']}")
        print(f"  Operaciones fallidas: {self.results['failed']}")
        print(f"  Tasa de éxito: {success_rate:.1f}%")
        print(f"  Tiempo promedio por operación: {avg_response*1000:.2f}ms")
        print(f"  Operaciones por segundo: {self.results['success']/total_time:.2f}")
        
        if self.results['errors']:
            print(f"\n  Errores más frecuentes:")
            error_counts = {}
            for error in self.results['errors']:
                error_type = error.split(':')[0]
                error_counts[error_type] = error_counts.get(error_type, 0) + 1
            
            for error_type, count in sorted(error_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
                print(f"    • {error_type}: {count}")
        
        print(f"{'='*60}\n")


def run_progressive_load_test():
    """Prueba progress: 10 usuarios -> 50 -> 100 -> 500."""
    test_cases = [10, 50, 100, 500]
    
    for num_users in test_cases:
        tester = WAPMoneyLoadTest()
        tester.run_load_test(num_users=num_users, workers=min(num_users, 20))
        print(f"Pausa de 5 segundos antes de siguiente prueba...\n")
        time.sleep(5)


if __name__ == "__main__":
    import sys
    
    print("╔═══════════════════════════════════════════════════════════╗")
    print("║  HERRAMIENTA DE PRUEBA DE CARGA - WAPMONEY                ║")
    print("╚═══════════════════════════════════════════════════════════╝")
    print("\nOpciones:")
    print("  1. Prueba simple (100 usuarios)")
    print("  2. Prueba intensiva (500 usuarios)")
    print("  3. Prueba progresiva (10/50/100/500 usuarios)")
    print("  4. Salir")
    
    choice = input("\nSeleccionar opción (1-4): ").strip()
    
    if choice == "1":
        tester = WAPMoneyLoadTest()
        tester.run_load_test(num_users=100, workers=10)
    elif choice == "2":
        tester = WAPMoneyLoadTest()
        tester.run_load_test(num_users=500, workers=20)
    elif choice == "3":
        run_progressive_load_test()
    else:
        print("Saliendo...")
        sys.exit(0)
    
    input("\nPresionar ENTER para salir...")
