import tkinter as tk
from tkinter import messagebox
import math

# 棋盘基础常量
BOARD_SIZE = 15
CELL_SIZE = 40
MARGIN = 40
CANVAS_WIDTH = MARGIN * 2 + CELL_SIZE * BOARD_SIZE
CANVAS_HEIGHT = MARGIN * 2 + CELL_SIZE * BOARD_SIZE
# 整体窗口高度，预留底部按钮空间
WINDOW_WIDTH = CANVAS_WIDTH
WINDOW_HEIGHT = CANVAS_HEIGHT + 150

# 棋子标记
BLACK = 1
WHITE = 2
EMPTY = 0

class GobangGame:
    def __init__(self, root):
        self.root = root
        self.root.title("五子棋 积分闯关完整版")
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.root.resizable(False, False)

        # 游戏数据
        self.score = 100          # 初始积分
        self.difficulty = 1       # 1简单 2中等 3困难
        self.current_level = 1
        self.max_level = 3
        self.board = [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
        self.current_player = BLACK
        self.game_over = False
        self.move_history = []     # 落子记录，用于悔棋
        self.is_online_two_player = False

        # 界面容器
        self.main_menu_frame = tk.Frame(root)
        self.game_frame = tk.Frame(root)
        self.score_display_label = None
        self.info_text_label = None
        self.canvas = None

        self.show_main_menu()

    # 清空所有界面组件
    def clear_all_frames(self):
        self.main_menu_frame.pack_forget()
        self.game_frame.pack_forget()
        for widget in self.main_menu_frame.winfo_children():
            widget.destroy()
        for widget in self.game_frame.winfo_children():
            widget.destroy()

    # ========== 主菜单界面 ==========
    def show_main_menu(self):
        self.clear_all_frames()
        self.main_menu_frame.pack(expand=True, fill="both")

        tk.Label(
            self.main_menu_frame, text="五子棋游戏",
            font=("黑体", 34, "bold")
        ).pack(pady=35)

        self.score_display_label = tk.Label(
            self.main_menu_frame, text=f"当前积分：{self.score} 分",
            font=("黑体", 16), fg="#c40000"
        )
        self.score_display_label.pack(pady=10)

        # 人机对战按钮
        tk.Button(
            self.main_menu_frame, text="人机对战 - 简单",
            width=24, height=2, font=("黑体",14),
            command=lambda:self.start_game(1, online=False)
        ).pack(pady=7)
        tk.Button(
            self.main_menu_frame, text="人机对战 - 中等",
            width=24, height=2, font=("黑体",14),
            command=lambda:self.start_game(2, online=False)
        ).pack(pady=7)
        tk.Button(
            self.main_menu_frame, text="人机对战 - 困难",
            width=24, height=2, font=("黑体",14),
            command=lambda:self.start_game(3, online=False)
        ).pack(pady=7)

        # 闯关模式
        tk.Button(
            self.main_menu_frame, text="闯关模式（逐级挑战）",
            width=24, height=2, font=("黑体",14,"bold"), bg="#ffaa33",
            command=self.start_level_game
        ).pack(pady=12)

        # 双人本地联机
        tk.Button(
            self.main_menu_frame, text="双人本地对战",
            width=24, height=2, font=("黑体",14), bg="#77dd77",
            command=self.start_two_player_online
        ).pack(pady=7)

        tk.Button(
            self.main_menu_frame, text="退出游戏",
            width=24, height=2, font=("黑体",14),
            command=self.root.quit
        ).pack(pady=18)

    def start_level_game(self):
        self.current_level = 1
        self.start_game(self.current_level, online=False)

    def start_two_player_online(self):
        messagebox.showinfo("双人对战", "黑白双方轮流点击棋盘落子，无AI")
        self.start_game(diff=0, online=True)

    # ========== 对局界面（重点：底部三个按钮固定显示） ==========
    def start_game(self, diff, online):
        self.is_online_two_player = online
        self.difficulty = diff
        self.clear_all_frames()
        self.game_frame.pack()
        self.reset_board_data()

        # 顶部信息文字
        top_info_frame = tk.Frame(self.game_frame)
        top_info_frame.pack(pady=4)
        if online:
            info_str = f"双人对战 | 当前积分：{self.score}"
        else:
            diff_name = ["简单", "中等", "困难"][diff - 1]
            info_str = f"闯关第{self.current_level}关 | AI难度：{diff_name} | 积分：{self.score}"
        self.info_text_label = tk.Label(
            top_info_frame, text=info_str,
            font=("黑体",14), fg="#c00000"
        )
        self.info_text_label.pack()

        # 棋盘画布
        self.canvas = tk.Canvas(
            self.game_frame, width=CANVAS_WIDTH, height=CANVAS_HEIGHT, bg="#DEB887"
        )
        self.canvas.pack(pady=6)
        self.canvas.bind("<Button-1>", self.mouse_click_board)

        # 底部按钮容器，独立Frame，全部横向排列，保证一定显示
        bottom_btn_frame = tk.Frame(self.game_frame, bg="#eeeeee")
        bottom_btn_frame.pack(pady=12, fill=tk.X)

        # 按钮1：悔棋(-10积分)
        btn_undo = tk.Button(
            bottom_btn_frame, text="悔棋 (-10积分)",
            width=15, height=2, font=("黑体",11),
            command=self.undo_chess
        )
        btn_undo.pack(side=tk.LEFT, padx=16)

        # 按钮2：重新开局
        btn_restart = tk.Button(
            bottom_btn_frame, text="重新开局",
            width=15, height=2, font=("黑体",11),
            command=lambda:self.start_game(self.difficulty, self.is_online_two_player)
        )
        btn_restart.pack(side=tk.LEFT, padx=16)

        # 按钮3：中途退出本局（红色）
        btn_exit = tk.Button(
            bottom_btn_frame, text="中途退出本局",
            width=15, height=2, font=("黑体",11), bg="#ff5555",
            command=self.show_main_menu
        )
        btn_exit.pack(side=tk.LEFT, padx=16)

        self.draw_full_board()

    # 重置棋盘数据
    def reset_board_data(self):
        self.board = [[EMPTY]*BOARD_SIZE for _ in range(BOARD_SIZE)]
        self.current_player = BLACK
        self.game_over = False
        self.move_history = []

    # 绘制完整棋盘、网格、星位、棋子
    def draw_full_board(self):
        self.canvas.delete("all")
        # 绘制横竖网格线
        for i in range(BOARD_SIZE):
            # 横线
            self.canvas.create_line(
                MARGIN, MARGIN + i * CELL_SIZE,
                MARGIN + (BOARD_SIZE-1)*CELL_SIZE, MARGIN + i * CELL_SIZE,
                fill="black"
            )
            # 竖线
            self.canvas.create_line(
                MARGIN + i * CELL_SIZE, MARGIN,
                MARGIN + i * CELL_SIZE, MARGIN + (BOARD_SIZE-1)*CELL_SIZE,
                fill="black"
            )
        # 天元+四星点位
        star_points = [3, 7, 11]
        for x in star_points:
            for y in star_points:
                cx = MARGIN + x * CELL_SIZE
                cy = MARGIN + y * CELL_SIZE
                self.canvas.create_oval(cx-6, cy-6, cx+6, cy+6, fill="black")
        # 绘制所有已落棋子
        for y in range(BOARD_SIZE):
            for x in range(BOARD_SIZE):
                val = self.board[y][x]
                if val != EMPTY:
                    self.draw_single_chess(x, y, val)

    # 绘制单颗棋子
    def draw_single_chess(self, x, y, color):
        center_x = MARGIN + x * CELL_SIZE
        center_y = MARGIN + y * CELL_SIZE
        radius = CELL_SIZE // 2 - 3
        if color == BLACK:
            self.canvas.create_oval(
                center_x-radius, center_y-radius,
                center_x+radius, center_y+radius,
                fill="black"
            )
        else:
            self.canvas.create_oval(
                center_x-radius, center_y-radius,
                center_x+radius, center_y+radius,
                fill="white", outline="black"
            )

    # 鼠标点击棋盘落子逻辑
    def mouse_click_board(self, event):
        if self.game_over:
            return
        # 双人对战模式
        if self.is_online_two_player:
            x_pos = round((event.x - MARGIN) / CELL_SIZE)
            y_pos = round((event.y - MARGIN) / CELL_SIZE)
            if 0 <= x_pos < BOARD_SIZE and 0 <= y_pos < BOARD_SIZE and self.board[y_pos][x_pos] == EMPTY:
                self.put_chess_record(x_pos, y_pos, self.current_player)
                if self.check_win_condition(x_pos, y_pos, self.current_player):
                    self.game_over = True
                    winner = "黑方" if self.current_player == BLACK else "白方"
                    reward = 30
                    self.score += reward
                    self.refresh_score_text()
                    messagebox.showinfo("对局胜利", f"{winner}获胜！奖励{reward}积分，当前积分：{self.score}")
                    return
                # 切换玩家
                self.current_player = WHITE if self.current_player == BLACK else BLACK
            return

        # 人机模式，仅玩家黑棋可操作
        if self.current_player != BLACK:
            return
        x_pos = round((event.x - MARGIN) / CELL_SIZE)
        y_pos = round((event.y - MARGIN) / CELL_SIZE)
        if 0 <= x_pos < BOARD_SIZE and 0 <= y_pos < BOARD_SIZE and self.board[y_pos][x_pos] == EMPTY:
            self.put_chess_record(x_pos, y_pos, BLACK)
            # 玩家胜利
            if self.check_win_condition(x_pos, y_pos, BLACK):
                self.game_over = True
                base_reward = {1:20, 2:50, 3:100}[self.difficulty]
                # 闯关额外加分
                if self.current_level > 1:
                    base_reward += 30
                self.score += base_reward
                self.refresh_score_text()
                if self.current_level < self.max_level:
                    messagebox.showinfo("闯关成功", f"通关第{self.current_level}关！获得{base_reward}积分，自动进入下一关")
                    self.current_level += 1
                    self.start_game(self.current_level, online=False)
                else:
                    messagebox.showinfo("全部通关", f"恭喜通关全部关卡，总积分：{self.score}")
                    self.show_main_menu()
                return
            # AI落子
            self.current_player = WHITE
            self.root.after(300, self.ai_auto_play)

    # 落子并记录历史
    def put_chess_record(self, x, y, player):
        self.board[y][x] = player
        self.move_history.append((x, y, player))
        self.draw_single_chess(x, y, player)

    # 悔棋核心功能
    def undo_chess(self):
        if self.game_over:
            messagebox.showwarning("提示", "对局已结束，无法悔棋")
            return
        if self.score < 10:
            messagebox.showerror("积分不足", "积分少于10分，不能悔棋！")
            return

        if self.is_online_two_player:
            # 双人模式只撤回一步
            if len(self.move_history) < 1:
                messagebox.showwarning("提示", "暂无棋子可撤回")
                return
            x, y, _ = self.move_history.pop()
            self.board[y][x] = EMPTY
            self.current_player = BLACK if self.current_player == WHITE else WHITE
        else:
            # 人机模式撤回玩家+AI两步
            if len(self.move_history) < 2:
                messagebox.showwarning("提示", "至少完成一轮才能悔棋")
                return
            # 先删AI
            x1, y1, _ = self.move_history.pop()
            self.board[y1][x1] = EMPTY
            # 再删玩家
            x2, y2, _ = self.move_history.pop()
            self.board[y2][x2] = EMPTY
            self.current_player = BLACK

        # 扣除积分并重绘界面
        self.score -= 10
        self.refresh_score_text()
        self.draw_full_board()
        messagebox.showinfo("悔棋成功", f"扣除10积分，剩余积分：{self.score}")

    # 刷新所有积分显示文本
    def refresh_score_text(self):
        self.score_display_label.config(text=f"当前积分：{self.score} 分")
        if self.is_online_two_player:
            info = f"双人对战 | 当前积分：{self.score}"
        else:
            diff_name = ["简单", "中等", "困难"][self.difficulty - 1]
            info = f"闯关第{self.current_level}关 | AI难度：{diff_name} | 积分：{self.score}"
        self.info_text_label.config(text=info)

    # 胜负判定：横、竖、两条斜线，五连即胜
    def check_win_condition(self, x, y, player):
        dir_list = [(1,0), (0,1), (1,1), (1,-1)]
        for dx, dy in dir_list:
            count = 1
            # 正向延伸
            cx, cy = x + dx, y + dy
            while 0 <= cx < BOARD_SIZE and 0 <= cy < BOARD_SIZE and self.board[cy][cx] == player:
                count += 1
                cx += dx
                cy += dy
            # 反向延伸
            cx, cy = x - dx, y - dy
            while 0 <= cx < BOARD_SIZE and 0 <= cy < BOARD_SIZE and self.board[cy][cx] == player:
                count += 1
                cx -= dx
                cy -= dy
            if count >= 5:
                return True
        return False

    # AI落子评分
    def get_pos_score(self, x, y, target_player):
        if self.board[y][x] != EMPTY:
            return -99999
        enemy = BLACK if target_player == WHITE else WHITE
        score = 0
        dirs = [(1,0), (0,1), (1,1), (1,-1)]
        for dx, dy in dirs:
            same = 0
            block_count = 0
            for step in (-1, 1):
                cnt = 0
                cx, cy = x + dx*step, y + dy*step
                while 0 <= cx < BOARD_SIZE and 0 <= cy < BOARD_SIZE and self.board[cy][cx] == target_player:
                    cnt += 1
                    cx += dx*step
                    cy += dy*step
                same += cnt
                ex, ey = x + dx*step*(cnt+1), y + dy*step*(cnt+1)
                if not (0 <= ex < BOARD_SIZE and 0 <= ey < BOARD_SIZE) or self.board[ey][ex] == enemy:
                    block_count += 1
            if same == 4:
                score += 100000
            elif same == 3 and block_count == 0:
                score += 10000
            elif same == 3 and block_count == 1:
                score += 1000
            elif same == 2 and block_count == 0:
                score += 500
            elif same == 2 and block_count == 1:
                score += 100
            elif same == 1 and block_count == 0:
                score += 10
        # 棋盘中心加分
        distance = math.sqrt((x - 7)**2 + (y - 7)**2)
        score += int(30 / (distance + 1))
        return score

    # 判断坐标附近是否有棋子（简单AI优化）
    def has_near_chess(self, x, y, radius):
        for dy in range(-radius, radius+1):
            for dx in range(-radius, radius+1):
                nx = x + dx
                ny = y + dy
                if 0 <= nx < BOARD_SIZE and 0 <= ny < BOARD_SIZE and self.board[ny][nx] != EMPTY:
                    return True
        return False

    # AI自动落子
    def ai_auto_play(self):
        best_x, best_y = 7, 7
        max_total_score = -999999
        search_radius = {1:3, 2:6, 3:14}[self.difficulty]
        for y in range(BOARD_SIZE):
            for x in range(BOARD_SIZE):
                if self.difficulty == 1 and not self.has_near_chess(x, y, search_radius):
                    continue
                attack_score = self.get_pos_score(x, y, WHITE)
                defend_score = self.get_pos_score(x, y, BLACK)
                total = attack_score + defend_score
                if total > max_total_score:
                    max_total_score = total
                    best_x, best_y = x, y
        self.put_chess_record(best_x, best_y, WHITE)
        # AI胜利
        if self.check_win_condition(best_x, best_y, WHITE):
            self.game_over = True
            messagebox.showinfo("对局失败", f"AI获胜！第{self.current_level}关重新挑战")
            self.start_game(self.difficulty, online=False)
            return
        self.current_player = BLACK

if __name__ == "__main__":
    root = tk.Tk()
    app = GobangGame(root)
    root.mainloop()