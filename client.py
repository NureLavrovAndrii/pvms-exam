import socket
import json
import random
import threading
import time

SERVER_ADDR = ('127.0.0.1', 5005)

def send_request(req):
    # Кожен запит відправляється через окремий датаграмний сокет
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(2.0)
    try:
        sock.sendto(json.dumps(req).encode('utf-8'), SERVER_ADDR)
        data, _ = sock.recvfrom(4096)
        return json.loads(data.decode('utf-8'))
    except Exception as e:
        return {'status': 'error', 'message': str(e)}
    finally:
        sock.close()

def manual_move():
    symbol = input("Символ (X/O): ").strip().upper()
    try:
        row = int(input("Рядок (0-99): "))
        col = int(input("Стовпець (0-99): "))
    except ValueError:
        print("Некоректні координати")
        return
        
        
    res = send_request({'action': 'move', 'symbol': symbol, 'row': row, 'col': col})
    print("Відповідь:", res)
    
    time.sleep(0.1)
    state = send_request({'action': 'state'})
    if state.get('status') == 'ok' and state.get('winner'):
        print(f"\n🎉 ГРУ ЗАВЕРШЕНО! Переможець: {state.get('winner')} 🎉\n")
def auto_moves():
    print("Надсилання 50 ходів одночасно...")
    success = 0
    symbols = ['X', 'O']
    lock = threading.Lock()
    
    def send_one():
        nonlocal success
        res = send_request({
            'action': 'move',
            'symbol': random.choice(symbols),
            'row': random.randint(0, 99),
            'col': random.randint(0, 99)
        })
        if res.get('status') == 'ok':
            with lock:
                success += 1

    threads = []
    # Симуляція одночасного приходу 50 запитів
    for _ in range(50):
        t = threading.Thread(target=send_one)
        t.start()
        threads.append(t)
    
    for t in threads:
        t.join()
        
    print(f"Прийнято сервером: {success}/50")
    
    time.sleep(0.5)
    state = send_request({'action': 'state'})
    if state.get('status') == 'ok' and state.get('winner'):
        print(f"\n🎉 ГРУ ЗАВЕРШЕНО ЗА РЕЗУЛЬТАТАМИ ЦИХ ХОДІВ! Переможець: {state.get('winner')} 🎉\n")
def check_state():
    res = send_request({'action': 'state'})
    if res.get('status') == 'ok':
        print(f"\nРозмір черги на сервері: {res.get('queue_size')}")
        print(f"Переможець: {res.get('winner') if res.get('winner') else 'Ще немає'}")
        
        history = res.get('history', [])
        print("Останні ходи:")
        for m in history[-20:]:  # Показуємо лише останні 20 ходів як текст
            print(f"  {m['symbol']} -> ({m['row']}, {m['col']})")
            
        print("\nСтан дошки:")
        board_size = 100
        occupied = {(m['row'], m['col']): m['symbol'] for m in history}
        
        # Виведення шапки (з номерами колонок)
        print("    ", end="")
        for c in range(board_size):
            print(f"{c:3}", end="")
        print()
        
        # Виведення рядків з дошки
        output = []
        for r in range(board_size):
            row_str = f"{r:3} "
            for c in range(board_size):
                sym = occupied.get((r, c), ".")
                row_str += f"{sym:>3}"
            output.append(row_str)
            
        print("\n".join(output))
    else:
        print("Помилка:", res)

def main():
    while True:
        print("\n1 - Надіслати хід вручну")
        print("2 - Згенерувати 50 запитів одночасно (авто)")
        print("3 - Перевірити стан гри")
        print("0 - Вихід")
        choice = input("Виберіть дію: ")
        
        if choice == '1':
            manual_move()
        elif choice == '2':
            auto_moves()
        elif choice == '3':
            check_state()
        elif choice == '0':
            break

if __name__ == '__main__':
    main()
