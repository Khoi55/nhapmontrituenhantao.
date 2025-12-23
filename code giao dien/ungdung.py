# -*- coding: utf-8 -*-
import pygame
import math
from queue import PriorityQueue

# --- CÀI ĐẶT CỬA SỔ VÀ CÁC HẰNG SỐ ---
WIDTH = 800  # Chiều rộng cửa sổ (nên là số chẵn)
WIN = pygame.display.set_mode((WIDTH, WIDTH))
pygame.display.set_caption("Mô phỏng Thuật toán Tìm đường đi A* (A-Star Pathfinding)")

# --- ĐỊNH NGHĨA MÀU SẮC ---
RED = (255, 0, 0)       # Đã duyệt (Closed Set)
GREEN = (0, 255, 0)     # Sẽ duyệt (Open Set)
BLUE = (0, 0, 255)      # Đường đi ngắn nhất
WHITE = (255, 255, 255) # Ô trống (Chưa duyệt)
BLACK = (0, 0, 0)       # Vật cản (Barrier)
PURPLE = (128, 0, 128)  # Điểm kết thúc (End)
ORANGE = (255, 165, 0)  # Điểm bắt đầu (Start)
GREY = (128, 128, 128)  # Đường lưới

# --- LỚP ĐẠI DIỆN CHO MỘT Ô (NODE) TRONG LƯỚI ---
class Node:
    def __init__(self, row, col, width, total_rows):
        self.row = row
        self.col = col
        self.x = row * width
        self.y = col * width
        self.color = WHITE
        self.neighbors = []
        self.width = width
        self.total_rows = total_rows

    def get_pos(self):
        return self.row, self.col

    # Các hàm kiểm tra trạng thái
    def is_closed(self):
        return self.color == RED

    def is_open(self):
        return self.color == GREEN

    def is_barrier(self):
        return self.color == BLACK

    def is_start(self):
        return self.color == ORANGE

    def is_end(self):
        return self.color == PURPLE

    # Các hàm thay đổi trạng thái
    def reset(self):
        self.color = WHITE

    def make_start(self):
        self.color = ORANGE

    def make_closed(self):
        self.color = RED

    def make_open(self):
        self.color = GREEN

    def make_barrier(self):
        self.color = BLACK

    def make_end(self):
        self.color = PURPLE

    def make_path(self):
        self.color = BLUE

    def draw(self, win):
        pygame.draw.rect(win, self.color, (self.x, self.y, self.width, self.width))

    def update_neighbors(self, grid):
        self.neighbors = []
        # Kiểm tra hàng xóm BÊN DƯỚI
        if self.row < self.total_rows - 1 and not grid[self.row + 1][self.col].is_barrier():
            self.neighbors.append(grid[self.row + 1][self.col])

        # Kiểm tra hàng xóm BÊN TRÊN
        if self.row > 0 and not grid[self.row - 1][self.col].is_barrier():
            self.neighbors.append(grid[self.row - 1][self.col])

        # Kiểm tra hàng xóm BÊN PHẢI
        if self.col < self.total_rows - 1 and not grid[self.row][self.col + 1].is_barrier():
            self.neighbors.append(grid[self.row][self.col + 1])

        # Kiểm tra hàng xóm BÊN TRÁI
        if self.col > 0 and not grid[self.row][self.col - 1].is_barrier():
            self.neighbors.append(grid[self.row][self.col - 1])

    def __lt__(self, other):
        return False

# --- HÀM HEURISTIC (Hàm ước lượng khoảng cách) ---
# Sử dụng khoảng cách Manhattan (L-distance)
def h(p1, p2):
    x1, y1 = p1
    x2, y2 = p2
    return abs(x1 - x2) + abs(y1 - y2)

# --- HÀM TÁI TẠO ĐƯỜNG ĐI ---
def reconstruct_path(came_from, current, draw):
    path_length = 0
    while current in came_from:
        current = came_from[current]
        if not current.is_start():
            current.make_path()
            path_length += 1
        draw()
    print(f"Độ dài đường đi ngắn nhất: {path_length + 1}")


# --- THUẬT TOÁN A* ---
def algorithm(draw, grid, start, end):
    count = 0
    open_set = PriorityQueue()
    open_set.put((0, count, start)) # (f_score, count, node)
    came_from = {}
    
    g_score = {node: float("inf") for row in grid for node in row}
    g_score[start] = 0
    
    f_score = {node: float("inf") for row in grid for node in row}
    f_score[start] = h(start.get_pos(), end.get_pos())

    open_set_hash = {start} # Giúp kiểm tra một node có trong open_set hay không nhanh hơn

    while not open_set.empty():
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()

        current = open_set.get()[2]
        open_set_hash.remove(current)

        if current == end:
            reconstruct_path(came_from, end, draw)
            end.make_end()
            start.make_start()
            return True

        for neighbor in current.neighbors:
            temp_g_score = g_score[current] + 1

            if temp_g_score < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = temp_g_score
                f_score[neighbor] = temp_g_score + h(neighbor.get_pos(), end.get_pos())
                if neighbor not in open_set_hash:
                    count += 1
                    open_set.put((f_score[neighbor], count, neighbor))
                    open_set_hash.add(neighbor)
                    neighbor.make_open()
        
        draw()

        if current != start:
            current.make_closed()

    return False

# --- CÁC HÀM TIỆN ÍCH CHO VIỆC VẼ ---
def make_grid(rows, width):
    grid = []
    gap = width // rows
    for i in range(rows):
        grid.append([])
        for j in range(rows):
            node = Node(i, j, gap, rows)
            grid[i].append(node)
    return grid

def draw_grid_lines(win, rows, width):
    gap = width // rows
    for i in range(rows):
        pygame.draw.line(win, GREY, (0, i * gap), (width, i * gap))
        for j in range(rows):
            pygame.draw.line(win, GREY, (j * gap, 0), (j * gap, width))

def draw_all(win, grid, rows, width):
    win.fill(WHITE)
    for row in grid:
        for node in row:
            node.draw(win)
    draw_grid_lines(win, rows, width)
    pygame.display.update()

def get_clicked_pos(pos, rows, width):
    gap = width // rows
    y, x = pos
    row = y // gap
    col = x // gap
    return row, col

# --- HÀM CHÍNH ĐIỀU KHIỂN CHƯƠNG TRÌNH ---
def main(win, width):
    ROWS = 50 # Số hàng/cột của lưới
    grid = make_grid(ROWS, width)
    start = None
    end = None
    run = True

    print("--- HƯỚNG DẪN SỬ DỤNG ---")
    print("1. Chuột TRÁI: Đặt điểm Bắt đầu (cam), Kết thúc (tím), và Vật cản (đen).")
    print("2. Chuột PHẢI: Xóa ô đã vẽ.")
    print("3. Phím SPACE: Bắt đầu chạy thuật toán tìm đường.")
    print("4. Phím 'C': Xóa sạch toàn bộ lưới để bắt đầu lại.")
    print("-------------------------")

    while run:
        draw_all(win, grid, ROWS, width)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False

            # Xử lý click chuột trái
            if pygame.mouse.get_pressed()[0]: 
                pos = pygame.mouse.get_pos()
                row, col = get_clicked_pos(pos, ROWS, width)
                node = grid[row][col]
                if not start and node != end:
                    start = node
                    start.make_start()
                elif not end and node != start:
                    end = node
                    end.make_end()
                elif node != end and node != start:
                    node.make_barrier()

            # Xử lý click chuột phải
            elif pygame.mouse.get_pressed()[2]:
                pos = pygame.mouse.get_pos()
                row, col = get_clicked_pos(pos, ROWS, width)
                node = grid[row][col]
                node.reset()
                if node == start:
                    start = None
                elif node == end:
                    end = None

            # Xử lý nhấn phím
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and start and end:
                    # Cập nhật hàng xóm cho tất cả các node trước khi chạy
                    for row in grid:
                        for node in row:
                            node.update_neighbors(grid)
                    
                    algorithm(lambda: draw_all(win, grid, ROWS, width), grid, start, end)

                if event.key == pygame.K_c:
                    start = None
                    end = None
                    grid = make_grid(ROWS, width)

    pygame.quit()

# --- ĐIỂM BẮT ĐẦU CHẠY CHƯƠNG TRÌNH ---
if __name__ == "__main__":
    main(WIN, WIDTH)