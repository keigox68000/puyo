import pyxel
import random

# --- 定数設定 ---
# 画面サイズ
SCREEN_WIDTH = 320
SCREEN_HEIGHT = 240

# フィールドのサイズ（ぷよの数）
FIELD_WIDTH = 6
FIELD_HEIGHT = 12
# フィールドの描画位置オフセット
FIELD_OFFSET_X = 80
FIELD_OFFSET_Y = 30

# ぷよのサイズ
PUYO_SIZE = 16

# ぷよの色（pyxelのカラーパレットに対応）
# 0: なし, 8:赤, 9:オレンジ, 10:黄, 11:緑, 12:シアン
PUYO_COLORS = [8, 9, 10, 11, 12]
OJAMA_PUYO_COLOR = 7  # おじゃまぷよの色

# ゲームの状態
STATE_PLAYING = 0
STATE_GAMEOVER = 1
STATE_CLEARING = 2  # ぷよ消滅中


class App:
    def __init__(self):
        """ゲームの初期化"""
        pyxel.init(SCREEN_WIDTH, SCREEN_HEIGHT, title="Pyxel Puyo Puyo", fps=60)

        # ゲームの状態
        self.game_state = STATE_PLAYING

        # フィールドを空の状態で初期化 (0はぷよがない状態)
        self.field = [[0 for _ in range(FIELD_WIDTH)] for _ in range(FIELD_HEIGHT)]

        # スコア
        self.score = 0

        # 落下速度制御
        self.fall_speed = 30  # フレーム数
        self.fall_counter = 0

        # 新しいぷよを生成
        self.new_puyo()

        # Pyxelの実行開始
        pyxel.run(self.update, self.draw)

    def new_puyo(self):
        """新しいぷよのペアを生成する"""
        # ゲームオーバーチェック
        if self.field[0][FIELD_WIDTH // 2 - 1] != 0:
            self.game_state = STATE_GAMEOVER
            return

        # 現在操作中のぷよ
        self.puyo_x = FIELD_WIDTH // 2 - 1  # 中心ぷよのX座標
        self.puyo_y = 0  # 中心ぷよのY座標
        self.puyo_color1 = random.choice(PUYO_COLORS)  # 中心ぷよの色
        self.puyo_color2 = random.choice(PUYO_COLORS)  # 回転ぷよの色

        # 0:上, 1:右, 2:下, 3:左
        self.puyo_rotation = 0

        # 次のぷよ
        self.next_puyo_color1 = random.choice(PUYO_COLORS)
        self.next_puyo_color2 = random.choice(PUYO_COLORS)

        # 状態をプレイ中に戻す
        self.game_state = STATE_PLAYING
        self.fall_counter = 0

    def update(self):
        """ゲームの状態を更新する (毎フレーム呼ばれる)"""
        if pyxel.btnp(pyxel.KEY_Q):
            pyxel.quit()

        if self.game_state == STATE_GAMEOVER:
            # ゲームオーバー時にRキーでリスタート
            if pyxel.btnp(pyxel.KEY_R):
                self.reset_game()
            return

        if self.game_state == STATE_PLAYING:
            self.handle_input()
            self.update_fall()

        elif self.game_state == STATE_CLEARING:
            # ぷよ消滅後の処理
            self.clear_puyos()

    def reset_game(self):
        """ゲームをリセットする"""
        self.field = [[0 for _ in range(FIELD_WIDTH)] for _ in range(FIELD_HEIGHT)]
        self.score = 0
        self.new_puyo()
        self.game_state = STATE_PLAYING

    def handle_input(self):
        """プレイヤーのキー入力を処理する"""
        # --- 左右移動 ---
        if pyxel.btnp(pyxel.KEY_LEFT, hold=5, repeat=5):
            if self.can_move(-1, 0):
                self.puyo_x -= 1
        if pyxel.btnp(pyxel.KEY_RIGHT, hold=5, repeat=5):
            if self.can_move(1, 0):
                self.puyo_x += 1

        # --- 高速落下 ---
        is_down_pressed = pyxel.btn(pyxel.KEY_DOWN)
        if is_down_pressed:
            self.fall_counter += self.fall_speed // 2  # 高速落下
            self.score += 1  # 高速落下ボーナス

        # --- 回転 ---
        if pyxel.btnp(pyxel.KEY_Z):  # 左回転
            self.rotate(-1)
        if pyxel.btnp(pyxel.KEY_X):  # 右回転
            self.rotate(1)

    def rotate(self, direction):
        """ぷよを回転させる"""
        original_rotation = self.puyo_rotation
        new_rotation = (self.puyo_rotation + direction + 4) % 4

        self.puyo_rotation = new_rotation

        # 回転した結果、壁や他のぷよにめり込むかチェック
        if not self.can_move(0, 0):
            # めり込む場合、壁ずらしを試みる
            if self.can_move(1, 0):  # 右にずらせるか
                self.puyo_x += 1
            elif self.can_move(-1, 0):  # 左にずらせるか
                self.puyo_x -= 1
            else:  # どちらにもずらせないなら回転を元に戻す
                self.puyo_rotation = original_rotation

    def update_fall(self):
        """ぷよの自然落下を処理する"""
        self.fall_counter += 1
        if self.fall_counter >= self.fall_speed:
            self.fall_counter = 0
            if self.can_move(0, 1):
                self.puyo_y += 1
            else:
                # ぷよをフィールドに固定する
                self.fix_puyo()
                # ぷよの消滅チェックと処理
                self.game_state = STATE_CLEARING
                self.clear_puyos()

    def get_child_puyo_pos(self):
        """回転ぷよの相対座標を取得する"""
        dx, dy = 0, 0
        if self.puyo_rotation == 0:
            dy = -1  # 上
        elif self.puyo_rotation == 1:
            dx = 1  # 右
        elif self.puyo_rotation == 2:
            dy = 1  # 下
        elif self.puyo_rotation == 3:
            dx = -1  # 左
        return self.puyo_x + dx, self.puyo_y + dy

    def can_move(self, dx, dy):
        """指定された方向にぷよが移動可能かチェックする"""
        # 中心ぷよの移動先
        next_x1, next_y1 = self.puyo_x + dx, self.puyo_y + dy
        # 回転ぷよの移動先
        child_x, child_y = self.get_child_puyo_pos()
        next_x2, next_y2 = child_x + dx, child_y + dy

        # 2つのぷよが両方とも移動可能かチェック
        return self.is_valid_pos(next_x1, next_y1) and self.is_valid_pos(
            next_x2, next_y2
        )

    def is_valid_pos(self, x, y):
        """指定された座標がフィールド内で有効かつ空きマスかチェックする"""
        # フィールドの範囲外か
        if not (0 <= x < FIELD_WIDTH and 0 <= y < FIELD_HEIGHT):
            return False
        # 他にぷよがあるか
        if self.field[y][x] != 0:
            return False
        return True

    def fix_puyo(self):
        """操作中のぷよをフィールドに固定する"""
        # 中心ぷよ
        self.field[self.puyo_y][self.puyo_x] = self.puyo_color1
        # 回転ぷよ
        child_x, child_y = self.get_child_puyo_pos()
        # 回転ぷよがフィールド外（上部）にある場合は無視
        if 0 <= child_y < FIELD_HEIGHT:
            self.field[child_y][child_x] = self.puyo_color2

    def clear_puyos(self):
        """連結したぷよを消し、落下処理を行う"""
        chain_count = 0
        while True:
            # 1. 消えるぷよのリストを探す
            to_clear = self.find_clearing_puyos()

            if not to_clear:
                # 消えるぷよがなければループを抜ける
                break

            chain_count += 1

            # 2. ぷよを消す & スコア計算
            cleared_count = len(to_clear)
            # 連鎖ボーナス (単純な例)
            chain_bonus = (chain_count * 2) if chain_count > 1 else 1
            self.score += cleared_count * 10 * chain_bonus

            for y, x in to_clear:
                self.field[y][x] = 0

            # 3. ぷよを落下させる
            self.apply_gravity()

        # 消えるものがなくなったら新しいぷよを生成
        self.new_puyo()

    def find_clearing_puyos(self):
        """4つ以上連結しているぷよの座標リストを返す"""
        to_clear = set()
        visited = set()

        for y in range(FIELD_HEIGHT):
            for x in range(FIELD_WIDTH):
                if self.field[y][x] == 0 or (y, x) in visited:
                    continue

                color = self.field[y][x]
                connected_group = self.find_connected_group(x, y, color)

                visited.update(connected_group)

                if len(connected_group) >= 4:
                    to_clear.update(connected_group)

        return list(to_clear)

    def find_connected_group(self, start_x, start_y, color):
        """指定された座標から同色の連結ぷよグループを探す (BFS)"""
        if color == 0:
            return set()

        q = [(start_y, start_x)]
        visited_in_group = set(q)

        while q:
            y, x = q.pop(0)

            # 上下左右の4方向をチェック
            for dy, dx in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                ny, nx = y + dy, x + dx

                if (
                    0 <= ny < FIELD_HEIGHT
                    and 0 <= nx < FIELD_WIDTH
                    and self.field[ny][nx] == color
                    and (ny, nx) not in visited_in_group
                ):
                    visited_in_group.add((ny, nx))
                    q.append((ny, nx))

        return visited_in_group

    def apply_gravity(self):
        """フィールド全体のぷよを落下させる"""
        for x in range(FIELD_WIDTH):
            empty_count = 0
            for y in range(FIELD_HEIGHT - 1, -1, -1):
                if self.field[y][x] == 0:
                    empty_count += 1
                elif empty_count > 0:
                    # 空白の上にぷよがあれば、その分だけ下に移動
                    self.field[y + empty_count][x] = self.field[y][x]
                    self.field[y][x] = 0

    def draw(self):
        """描画処理 (毎フレーム呼ばれる)"""
        # 背景を黒で塗りつぶす
        pyxel.cls(0)

        # UIテキストの描画
        pyxel.text(20, 10, "PUYO PUYO", 7)
        pyxel.text(SCREEN_WIDTH - 80, 10, f"SCORE: {self.score}", 7)

        # NEXTぷよの表示
        next_area_x = FIELD_OFFSET_X + FIELD_WIDTH * PUYO_SIZE + 30
        pyxel.text(next_area_x, 40, "NEXT", 7)
        self.draw_puyo(next_area_x, 60, self.next_puyo_color1)
        self.draw_puyo(next_area_x, 60 + PUYO_SIZE, self.next_puyo_color2)

        # フィールドの枠を描画
        self.draw_field_frame()

        # フィールド内の固定されたぷよを描画
        for y in range(FIELD_HEIGHT):
            for x in range(FIELD_WIDTH):
                color = self.field[y][x]
                if color != 0:
                    self.draw_puyo(
                        FIELD_OFFSET_X + x * PUYO_SIZE,
                        FIELD_OFFSET_Y + y * PUYO_SIZE,
                        color,
                    )

        # 操作中のぷよを描画
        if self.game_state == STATE_PLAYING:
            # 中心ぷよ
            self.draw_puyo(
                FIELD_OFFSET_X + self.puyo_x * PUYO_SIZE,
                FIELD_OFFSET_Y + self.puyo_y * PUYO_SIZE,
                self.puyo_color1,
            )
            # 回転ぷよ
            child_x, child_y = self.get_child_puyo_pos()
            self.draw_puyo(
                FIELD_OFFSET_X + child_x * PUYO_SIZE,
                FIELD_OFFSET_Y + child_y * PUYO_SIZE,
                self.puyo_color2,
            )

        # ゲームオーバー表示
        if self.game_state == STATE_GAMEOVER:
            pyxel.text(
                SCREEN_WIDTH // 2 - 25,
                SCREEN_HEIGHT // 2 - 10,
                "GAME OVER",
                pyxel.COLOR_RED,
            )
            pyxel.text(
                SCREEN_WIDTH // 2 - 35, SCREEN_HEIGHT // 2, "PRESS R TO RESTART", 7
            )

    def draw_puyo(self, x, y, color):
        """指定された座標にぷよを1つ描画する"""
        if color == 0:
            return
        # 円でぷよを描画
        pyxel.circ(x + PUYO_SIZE // 2, y + PUYO_SIZE // 2, PUYO_SIZE // 2 - 1, color)
        # ぷよの目に当たる部分を白で描画
        pyxel.pset(x + PUYO_SIZE // 2 - 2, y + PUYO_SIZE // 2 - 2, 7)
        pyxel.pset(x + PUYO_SIZE // 2 + 2, y + PUYO_SIZE // 2 - 2, 7)

    def draw_field_frame(self):
        """フィールドの枠を描画する"""
        x = FIELD_OFFSET_X - 1
        y = FIELD_OFFSET_Y - 1
        w = FIELD_WIDTH * PUYO_SIZE + 2
        h = FIELD_HEIGHT * PUYO_SIZE + 2
        pyxel.rectb(x, y, w, h, pyxel.COLOR_WHITE)


# アプリケーションの実行
App()
