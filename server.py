import socket
import threading
import queue
import json

BOARD_SIZE = 100
WIN_LENGTH = 5
MAX_QUEUE = 50

class TicTacToeServer:
    def __init__(self, host='127.0.0.1', port=5005):
        self.host = host
        self.port = port
        # Ігрове поле 100х100
        self.board = [['' for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
        # Черга на 50 запитів
        self.q = queue.Queue(maxsize=MAX_QUEUE)
        self.history = []
        self.winner = None
        self.lock = threading.Lock()
        
        # Використовуємо UDP сокет
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind((self.host, self.port))
        
    def start(self):
        # Запускаємо окрмий потік для обробки черги
        worker = threading.Thread(target=self.process_queue, daemon=True)
        worker.start()
        
        print(f"Сервер запущено на {self.host}:{self.port} (UDP)")
        while True:
            data, addr = self.sock.recvfrom(2048)
            # Обробляємо кожен запит в окремому потоці (симуляція потокових сокетів при UDP)
            threading.Thread(target=self.handle_client, args=(data, addr), daemon=True).start()

    def handle_client(self, data, addr):
        try:
            req = json.loads(data.decode('utf-8'))
            action = req.get('action')
            
            if action == 'move':
                if self.winner:
                    self.send_resp({'status': 'error', 'message': f'Гра завершена. Переможець: {self.winner}'}, addr)
                    return
                # Перевірка на переповнення черги
                if self.q.full():
                    self.send_resp({'status': 'error', 'message': 'Черга переповнена (макс 50)'}, addr)
                    return
                
                # Додаємо запит у чергу
                self.q.put(req)
                self.send_resp({'status': 'ok', 'message': 'Хід додано до черги'}, addr)
                
            elif action == 'state':
                with self.lock:
                    self.send_resp({
                        'status': 'ok',
                        'winner': self.winner,
                        'queue_size': self.q.qsize(),
                        'history': self.history # Повертаємо всі ходи для відображення дошки
                    }, addr)
        except Exception as e:
            self.send_resp({'status': 'error', 'message': str(e)}, addr)

    def send_resp(self, resp, addr):
        self.sock.sendto(json.dumps(resp).encode('utf-8'), addr)

    def process_queue(self):
        while True:
            # Послідовно забираємо позиції з черги
            move = self.q.get()
            self.apply_move(move)
            self.q.task_done()

    def apply_move(self, move):
        with self.lock:
            if self.winner:
                return
            
            r, c, symbol = move.get('row'), move.get('col'), move.get('symbol')
            if r is None or c is None or symbol is None:
                return
                
            if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and self.board[r][c] == '':
                self.board[r][c] = symbol
                self.history.append({'row': r, 'col': c, 'symbol': symbol})
                # Перевірка на виграш (5 однакових підряд)
                if self.check_win(r, c, symbol):
                    self.winner = symbol
                    print(f"Гравець {symbol} переміг!")

    def check_win(self, r, c, symbol):
        dirs = [(1, 0), (0, 1), (1, 1), (1, -1)]
        for dr, dc in dirs:
            count = 1
            # Шукаємо в одному напрямку
            nr, nc = r + dr, c + dc
            while 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE and self.board[nr][nc] == symbol:
                count += 1
                nr += dr
                nc += dc
            # Шукаємо в протилежному напрямку
            nr, nc = r - dr, c - dc
            while 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE and self.board[nr][nc] == symbol:
                count += 1
                nr -= dr
                nc -= dc
                
            if count >= WIN_LENGTH:
                return True
        return False

if __name__ == '__main__':
    server = TicTacToeServer()
    server.start()
