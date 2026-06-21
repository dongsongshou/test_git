class GomokuAI:
    """快速启发式 AI，无搜索，纯模式匹配"""

    def __init__(self, depth=1):
        self.depth = 1  # 忽略深度参数

    def get_move(self, game):
        board = game.board
        size = game.size

        # 第一步
        if len(game.move_history) == 0:
            return (size // 2, size // 2)

        if len(game.move_history) == 1:
            r, c = game.move_history[0][:2]
            return (r + 1, c) if r + 1 < size else (r - 1, c)

        best_score = -1
        best_move = None

        # 遍历所有空位
        for r in range(size):
            for c in range(size):
                if board[r][c] != EMPTY:
                    continue

                # 快速评分：进攻 + 防守
                score = self._evaluate(board, size, r, c, WHITE)  # AI 进攻
                score += self._evaluate(board, size, r, c, BLACK) * 0.95  # 防守

                if score > best_score:
                    best_score = score
                    best_move = (r, c)

        return best_move if best_move else (size // 2, size // 2)

    def _evaluate(self, board, size, row, col, player):
        """评估某位置对某玩家的价值"""
        board[row][col] = player
        max_score = 0

        for dr, dc in DIRECTIONS:
            count = 1
            open_ends = 0

            # 正方向
            r, c = row + dr, col + dc
            while 0 <= r < size and 0 <= c < size and board[r][c] == player:
                count += 1
                r += dr
                c += dc
            if 0 <= r < size and 0 <= c < size and board[r][c] == EMPTY:
                open_ends += 1

            # 反方向
            r, c = row - dr, col - dc
            while 0 <= r < size and 0 <= c < size and board[r][c] == player:
                count += 1
                r -= dr
                c -= dc
            if 0 <= r < size and 0 <= c < size and board[r][c] == EMPTY:
                open_ends += 1

            # 评分
            if count >= 5:
                max_score = max(max_score, 100000)
            elif count == 4 and open_ends >= 1:
                max_score = max(max_score, 10000)
            elif count == 4 and open_ends == 0:
                max_score = max(max_score, 1000)
            elif count == 3 and open_ends == 2:
                max_score = max(max_score, 1000)
            elif count == 3 and open_ends == 1:
                max_score = max(max_score, 100)
            elif count == 2 and open_ends == 2:
                max_score = max(max_score, 50)

        board[row][col] = EMPTY
        return max_score