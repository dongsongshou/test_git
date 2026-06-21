#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gomoku (Five-in-a-Row) Game with Human vs AI
使用 tkinter 的图形界面五子棋，支持人机对战
"""

import tkinter as tk
from tkinter import messagebox
import random
import copy

# ==================== 游戏常量 ====================

BOARD_SIZE = 15  # 15x15 棋盘
CELL_SIZE = 40  # 每个格子像素大小
MARGIN = 30  # 边距
STONE_RADIUS = 18

# 棋子类型
EMPTY = 0
BLACK = 1  # 玩家（黑棋）
WHITE = 2  # AI（白棋）

# 评估分数表（五子棋棋型评分）
SCORE_TABLE = {
    "FIVE": 100000,  # 连五
    "OPEN_FOUR": 10000,  # 活四
    "FOUR": 1000,  # 冲四
    "OPEN_THREE": 1000,  # 活三
    "THREE": 100,  # 眠三
    "OPEN_TWO": 100,  # 活二
    "TWO": 10,  # 眠二
    "OPEN_ONE": 10,  # 活一
    "ONE": 1,  # 眠一
}

# 方向向量：横、竖、左斜、右斜
DIRECTIONS = [
    (0, 1),  # 横向
    (1, 0),  # 纵向
    (1, 1),  # 右下斜
    (1, -1),  # 左下斜
]


# ==================== 游戏逻辑类 ====================

class GomokuLogic:
    def __init__(self, size=BOARD_SIZE):
        self.size = size
        self.board = [[EMPTY] * size for _ in range(size)]
        self.current_player = BLACK
        self.game_over = False
        self.winner = None
        self.move_history = []

    def reset(self):
        """重置游戏"""
        self.board = [[EMPTY] * self.size for _ in range(self.size)]
        self.current_player = BLACK
        self.game_over = False
        self.winner = None
        self.move_history = []

    def is_valid_move(self, row, col):
        """检查落子是否合法"""
        if self.game_over:
            return False
        if row < 0 or row >= self.size or col < 0 or col >= self.size:
            return False
        return self.board[row][col] == EMPTY

    def make_move(self, row, col):
        """落子"""
        if not self.is_valid_move(row, col):
            return False

        self.board[row][col] = self.current_player
        self.move_history.append((row, col, self.current_player))

        # 检查是否获胜
        if self.check_win(row, col):
            self.game_over = True
            self.winner = self.current_player
            return True

        # 检查是否平局（棋盘满了）
        if len(self.move_history) >= self.size * self.size:
            self.game_over = True
            self.winner = None  # 平局
            return True

        # 切换玩家
        self.current_player = WHITE if self.current_player == BLACK else BLACK
        return True

    def check_win(self, row, col):
        """检查某位置落子后是否五连"""
        player = self.board[row][col]
        if player == EMPTY:
            return False

        for dr, dc in DIRECTIONS:
            count = 1  # 当前位置算1个

            # 正方向
            r, c = row + dr, col + dc
            while 0 <= r < self.size and 0 <= c < self.size and self.board[r][c] == player:
                count += 1
                r += dr
                c += dc

            # 反方向
            r, c = row - dr, col - dc
            while 0 <= r < self.size and 0 <= c < self.size and self.board[r][c] == player:
                count += 1
                r -= dr
                c -= dc

            if count >= 5:
                return True

        return False

    def get_empty_positions(self):
        """获取所有空位"""
        positions = []
        for r in range(self.size):
            for c in range(self.size):
                if self.board[r][c] == EMPTY:
                    positions.append((r, c))
        return positions

    def undo(self):
        """悔棋（撤销一步）"""
        if len(self.move_history) == 0:
            return False

        # 如果是AI回合，需要撤销两步（玩家和AI各一步）
        steps_to_undo = 1 if self.current_player == BLACK else 2

        for _ in range(steps_to_undo):
            if len(self.move_history) > 0:
                row, col, player = self.move_history.pop()
                self.board[row][col] = EMPTY
                self.current_player = player

        self.game_over = False
        self.winner = None
        return True


# ==================== AI 类 ====================

class GomokuAI:
    """
    五子棋 AI，使用启发式评估 +  minimax 搜索（带 alpha-beta 剪枝）
    """

    def __init__(self, depth=2):
        self.depth = depth  # 搜索深度
        self.max_candidates = 10  # 每次只评估最有潜力的位置

    def get_move(self, game):
        """获取 AI 的最佳落子位置"""
        board = game.board
        size = game.size

        # 第一步：下在中心附近
        if len(game.move_history) == 0:
            center = size // 2
            return (center, center)

        if len(game.move_history) == 1:
            # 第二步：下在玩家旁边
            first_move = game.move_history[0]
            neighbors = self._get_neighbors(first_move[0], first_move[1], size, 1)
            return random.choice(neighbors)

        # 使用 minimax 搜索
        best_score = -float('inf')
        best_move = None

        # 获取候选位置（已有棋子周围的空位）
        candidates = self._get_candidates(board, size)

        for row, col in candidates[:self.max_candidates]:
            board[row][col] = WHITE  # 假设AI下这里

            score = self._minimax(board, size, self.depth - 1, -float('inf'), float('inf'), False, row, col)

            board[row][col] = EMPTY  # 恢复

            if score > best_score:
                best_score = score
                best_move = (row, col)

        return best_move if best_move else random.choice(candidates)

    def _get_candidates(self, board, size):
        """获取候选位置：已有棋子周围的空位，按启发式评分排序"""
        candidates = []

        for r in range(size):
            for c in range(size):
                if board[r][c] == EMPTY:
                    # 检查周围是否有棋子
                    has_neighbor = False
                    for dr in [-1, 0, 1]:
                        for dc in [-1, 0, 1]:
                            if dr == 0 and dc == 0:
                                continue
                            nr, nc = r + dr, c + dc
                            if 0 <= nr < size and 0 <= nc < size and board[nr][nc] != EMPTY:
                                has_neighbor = True
                                break
                        if has_neighbor:
                            break

                    if has_neighbor or len(self._get_all_moves(board, size)) == 0:
                        # 评估这个位置
                        score = self._evaluate_position(board, size, r, c, WHITE)
                        candidates.append((score, r, c))

        # 按评分降序排列
        candidates.sort(reverse=True)
        return [(r, c) for _, r, c in candidates]

    def _get_all_moves(self, board, size):
        """获取所有已落子位置"""
        moves = []
        for r in range(size):
            for c in range(size):
                if board[r][c] != EMPTY:
                    moves.append((r, c))
        return moves

    def _get_neighbors(self, row, col, size, distance=1):
        """获取某位置周围的空位"""
        neighbors = []
        for dr in range(-distance, distance + 1):
            for dc in range(-distance, distance + 1):
                if dr == 0 and dc == 0:
                    continue
                r, c = row + dr, col + dc
                if 0 <= r < size and 0 <= c < size:
                    neighbors.append((r, c))
        return neighbors

    def _minimax(self, board, size, depth, alpha, beta, is_maximizing, last_row, last_col):
        """Minimax 算法 with Alpha-Beta 剪枝"""
        # 检查游戏是否结束
        if self._check_win_fast(board, size, last_row, last_col):
            # 上一步是谁下的？
            last_player = board[last_row][last_col]
            if last_player == WHITE:
                return 100000  # AI 赢
            else:
                return -100000  # 玩家赢

        if depth == 0:
            return self._evaluate_board(board, size)

        candidates = self._get_candidates(board, size)

        if is_maximizing:  # AI 的回合（最大化）
            max_eval = -float('inf')
            for row, col in candidates[:self.max_candidates]:
                board[row][col] = WHITE
                eval_score = self._minimax(board, size, depth - 1, alpha, beta, False, row, col)
                board[row][col] = EMPTY
                max_eval = max(max_eval, eval_score)
                alpha = max(alpha, eval_score)
                if beta <= alpha:
                    break
            return max_eval
        else:  # 玩家的回合（最小化）
            min_eval = float('inf')
            for row, col in candidates[:self.max_candidates]:
                board[row][col] = BLACK
                eval_score = self._minimax(board, size, depth - 1, alpha, beta, True, row, col)
                board[row][col] = EMPTY
                min_eval = min(min_eval, eval_score)
                beta = min(beta, eval_score)
                if beta <= alpha:
                    break
            return min_eval

    def _check_win_fast(self, board, size, row, col):
        """快速检查是否获胜"""
        if board[row][col] == EMPTY:
            return False
        player = board[row][col]

        for dr, dc in DIRECTIONS:
            count = 1
            r, c = row + dr, col + dc
            while 0 <= r < size and 0 <= c < size and board[r][c] == player:
                count += 1
                r += dr
                c += dc
            r, c = row - dr, col - dc
            while 0 <= r < size and 0 <= c < size and board[r][c] == player:
                count += 1
                r -= dr
                c -= dc
            if count >= 5:
                return True
        return False

    def _evaluate_board(self, board, size):
        """评估整个棋盘（AI 视角）"""
        score = 0
        for r in range(size):
            for c in range(size):
                if board[r][c] == WHITE:
                    score += self._evaluate_position(board, size, r, c, WHITE)
                elif board[r][c] == BLACK:
                    score -= self._evaluate_position(board, size, r, c, BLACK)
        return score

    def _evaluate_position(self, board, size, row, col, player):
        """评估某个位置对某玩家的价值（包含进攻和防守）"""
        if board[row][col] == EMPTY:
            # 评估如果下在这里的价值
            score = 0
            board[row][col] = player
            score += self._evaluate_point(board, size, row, col, player)
            board[row][col] = EMPTY
            return score
        else:
            return self._evaluate_point(board, size, row, col, player)

    def _evaluate_point(self, board, size, row, col, player):
        """评估某个已落子位置的价值"""
        score = 0
        opponent = BLACK if player == WHITE else WHITE

        for dr, dc in DIRECTIONS:
            # 统计该方向上的棋型
            line = self._get_line(board, size, row, col, dr, dc)

            # 评估该方向的棋型
            score += self._evaluate_line(line, player)

        return score

    def _get_line(self, board, size, row, col, dr, dc):
        """获取某方向上以 (row, col) 为中心的9格线路（包含边界标记）"""
        line = []
        # 向正方向取4格
        for i in range(1, 5):
            r, c = row + dr * i, col + dc * i
            if 0 <= r < size and 0 <= c < size:
                line.append(board[r][c])
            else:
                line.append(-1)  # 边界

        # 中心点
        line.insert(0, board[row][col])

        # 向反方向取4格
        for i in range(1, 5):
            r, c = row - dr * i, col - dc * i
            if 0 <= r < size and 0 <= c < size:
                line.insert(0, board[r][c])
            else:
                line.insert(0, -1)  # 边界

        return line

    def _evaluate_line(self, line, player):
        """评估一条线路上的棋型价值"""
        score = 0
        opponent = BLACK if player == WHITE else WHITE

        # 将线路转换为字符串表示
        # 0=空, 1=player, 2=opponent, -1=边界
        # 简化为：只关心连续的 player 棋子

        # 找连续的 player 棋子
        for length in range(5, 0, -1):
            for start in range(len(line) - length + 1):
                segment = line[start:start + length]

                # 检查是否是纯 player 的连续棋子
                if all(x == player for x in segment):
                    # 检查两端
                    left_open = start > 0 and line[start - 1] == EMPTY
                    right_open = start + length < len(line) and line[start + length] == EMPTY

                    # 根据长度和开放程度评分
                    if length == 5:
                        return SCORE_TABLE["FIVE"]
                    elif length == 4:
                        if left_open and right_open:
                            score += SCORE_TABLE["OPEN_FOUR"]
                        elif left_open or right_open:
                            score += SCORE_TABLE["FOUR"]
                    elif length == 3:
                        if left_open and right_open:
                            score += SCORE_TABLE["OPEN_THREE"]
                        elif left_open or right_open:
                            score += SCORE_TABLE["THREE"]
                    elif length == 2:
                        if left_open and right_open:
                            score += SCORE_TABLE["OPEN_TWO"]
                        elif left_open or right_open:
                            score += SCORE_TABLE["TWO"]
                    elif length == 1:
                        if left_open and right_open:
                            score += SCORE_TABLE["OPEN_ONE"]
                        elif left_open or right_open:
                            score += SCORE_TABLE["ONE"]

        return score


# ==================== 图形界面类 ====================

class GomokuGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("五子棋 - 人机对战")
        self.root.resizable(False, False)

        # 游戏逻辑
        self.game = GomokuLogic()
        self.ai = GomokuAI(depth=2)
        self.ai_thinking = False

        # 计算画布大小
        self.canvas_size = MARGIN * 2 + (BOARD_SIZE - 1) * CELL_SIZE

        # 创建界面
        self._create_widgets()

        # 绑定事件
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<Motion>", self._on_hover)

        # 显示提示
        self._show_hint()

    def _create_widgets(self):
        """创建界面组件"""
        # 顶部信息栏
        self.info_frame = tk.Frame(self.root, bg="#f0f0f0", padx=10, pady=10)
        self.info_frame.pack(fill=tk.X)

        self.status_label = tk.Label(
            self.info_frame,
            text="黑棋（玩家）先手",
            font=("微软雅黑", 14, "bold"),
            bg="#f0f0f0"
        )
        self.status_label.pack(side=tk.LEFT)

        # 按钮栏
        self.button_frame = tk.Frame(self.root, bg="#f0f0f0", pady=5)
        self.button_frame.pack(fill=tk.X)

        self.restart_btn = tk.Button(
            self.button_frame,
            text="重新开始",
            font=("微软雅黑", 12),
            command=self._restart,
            bg="#4CAF50", fg="white", activebackground="#45a049",
            padx=20, pady=5
        )
        self.restart_btn.pack(side=tk.LEFT, padx=10)

        self.undo_btn = tk.Button(
            self.button_frame,
            text="悔棋",
            font=("微软雅黑", 12),
            command=self._undo,
            bg="#FF9800", fg="white", activebackground="#f57c00",
            padx=20, pady=5
        )
        self.undo_btn.pack(side=tk.LEFT, padx=10)

        self.difficulty_label = tk.Label(
            self.button_frame,
            text="AI难度:",
            font=("微软雅黑", 11),
            bg="#f0f0f0"
        )
        self.difficulty_label.pack(side=tk.LEFT, padx=(30, 5))

        self.difficulty_var = tk.StringVar(value="中等")
        self.difficulty_menu = tk.OptionMenu(
            self.button_frame,
            self.difficulty_var,
            "简单", "中等", "困难",
            command=self._change_difficulty
        )
        self.difficulty_menu.config(font=("微软雅黑", 11))
        self.difficulty_menu.pack(side=tk.LEFT)

        # 棋盘画布
        self.canvas = tk.Canvas(
            self.root,
            width=self.canvas_size,
            height=self.canvas_size,
            bg="#E8C97A"  # 棋盘背景色（木色）
        )
        self.canvas.pack(padx=10, pady=10)

        # 绘制棋盘
        self._draw_board()

    def _draw_board(self):
        """绘制棋盘网格和星位"""
        # 绘制网格线
        for i in range(BOARD_SIZE):
            # 横线
            y = MARGIN + i * CELL_SIZE
            self.canvas.create_line(
                MARGIN, y,
                MARGIN + (BOARD_SIZE - 1) * CELL_SIZE, y,
                width=1
            )
            # 纵线
            x = MARGIN + i * CELL_SIZE
            self.canvas.create_line(
                x, MARGIN,
                x, MARGIN + (BOARD_SIZE - 1) * CELL_SIZE,
                width=1
            )

        # 绘制星位（天元及周围）
        star_points = [
            (3, 3), (3, 7), (3, 11),
            (7, 3), (7, 7), (7, 11),
            (11, 3), (11, 7), (11, 11)
        ]
        for r, c in star_points:
            x = MARGIN + c * CELL_SIZE
            y = MARGIN + r * CELL_SIZE
            self.canvas.create_oval(
                x - 3, y - 3, x + 3, y + 3,
                fill="black", outline="black"
            )

    def _draw_stone(self, row, col, player):
        """绘制棋子"""
        x = MARGIN + col * CELL_SIZE
        y = MARGIN + row * CELL_SIZE

        if player == BLACK:
            # 黑棋（带立体感）
            self.canvas.create_oval(
                x - STONE_RADIUS, y - STONE_RADIUS,
                x + STONE_RADIUS, y + STONE_RADIUS,
                fill="black", outline="black"
            )
            # 高光
            self.canvas.create_oval(
                x - STONE_RADIUS + 5, y - STONE_RADIUS + 5,
                x - STONE_RADIUS + 12, y - STONE_RADIUS + 12,
                fill="#333333", outline="#333333"
            )
        else:
            # 白棋
            self.canvas.create_oval(
                x - STONE_RADIUS, y - STONE_RADIUS,
                x + STONE_RADIUS, y + STONE_RADIUS,
                fill="white", outline="#cccccc"
            )
            # 高光
            self.canvas.create_oval(
                x - STONE_RADIUS + 5, y - STONE_RADIUS + 5,
                x - STONE_RADIUS + 12, y - STONE_RADIUS + 12,
                fill="#f0f0f0", outline="#f0f0f0"
            )

        # 标记最新落子（小红点）
        self.canvas.create_oval(
            x - 3, y - 3, x + 3, y + 3,
            fill="red", outline="red", tags="last_move"
        )

    def _on_click(self, event):
        """鼠标点击事件"""
        if self.game.game_over or self.ai_thinking:
            return

        # 计算点击位置对应的棋盘坐标
        col = round((event.x - MARGIN) / CELL_SIZE)
        row = round((event.y - MARGIN) / CELL_SIZE)

        # 检查是否有效
        if not self.game.is_valid_move(row, col):
            return

        # 玩家落子
        self._make_move(row, col)

        # 如果游戏结束，不再进行AI回合
        if self.game.game_over:
            return

        # AI 回合
        self._ai_move()

    def _make_move(self, row, col):
        """执行落子并更新界面"""
        player = self.game.current_player
        self.game.make_move(row, col)
        self._draw_stone(row, col, player)

        # 清除之前的最后落子标记
        self.canvas.delete("last_move")
        # 重新标记
        x = MARGIN + col * CELL_SIZE
        y = MARGIN + row * CELL_SIZE
        self.canvas.create_oval(
            x - 3, y - 3, x + 3, y + 3,
            fill="red", outline="red", tags="last_move"
        )

        # 更新状态
        self._update_status()

        # 检查游戏结束
        if self.game.game_over:
            self._game_over()

    def _ai_move(self):
        """AI 落子"""
        self.ai_thinking = True
        self.status_label.config(text="AI 思考中...", fg="blue")
        self.root.update()

        # 获取 AI 最佳落子
        move = self.ai.get_move(self.game)

        if move:
            row, col = move
            self._make_move(row, col)

        self.ai_thinking = False

    def _update_status(self):
        """更新状态显示"""
        if self.game.game_over:
            if self.game.winner == BLACK:
                self.status_label.config(text="🎉 黑棋（玩家）获胜！", fg="green")
            elif self.game.winner == WHITE:
                self.status_label.config(text="🤖 白棋（AI）获胜！", fg="red")
            else:
                self.status_label.config(text="🤝 平局！", fg="orange")
        else:
            if self.game.current_player == BLACK:
                self.status_label.config(text="轮到黑棋（玩家）", fg="black")
            else:
                self.status_label.config(text="轮到白棋（AI）", fg="blue")

    def _game_over(self):
        """游戏结束处理"""
        if self.game.winner == BLACK:
            message = "恭喜你赢了！🎉"
        elif self.game.winner == WHITE:
            message = "AI 获胜，再接再厉！🤖"
        else:
            message = "平局！🤝"

        # 延迟显示，让玩家看到最后一步
        self.root.after(500, lambda: messagebox.showinfo("游戏结束", message))

    def _restart(self):
        """重新开始"""
        # 清除所有棋子
        self.canvas.delete("all")
        # 重绘棋盘
        self._draw_board()
        # 重置游戏
        self.game.reset()
        self.ai_thinking = False
        self._update_status()

    def _undo(self):
        """悔棋（撤销玩家和AI各一步）"""
        if self.ai_thinking:
            return

        # 悔棋两步（玩家和AI）
        if self.game.undo():
            # 重绘棋盘
            self.canvas.delete("all")
            self._draw_board()

            for row, col, player in self.game.move_history:
                self._draw_stone(row, col, player)

            self._update_status()

    def _on_hover(self, event):
        """鼠标悬停效果（可选）"""
        pass  # 可以添加悬停提示

    def _change_difficulty(self, value):
        """切换难度"""
        if value == "简单":
            self.ai.depth = 1
        elif value == "中等":
            self.ai.depth = 2
        else:
            self.ai.depth = 3

    def _show_hint(self):
        """显示操作提示"""
        hint = """操作说明：
• 点击棋盘交叉点落子（黑棋）
• AI 自动以白棋回应
• 先连成五子者获胜
• 可悔棋或重新开始"""

        self.status_label.config(text="黑棋（玩家）先手 - 点击棋盘开始")


# ==================== 主程序 ====================

def main():
    root = tk.Tk()
    app = GomokuGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()