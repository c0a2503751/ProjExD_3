import math  # 追加４：atan2とdegreesを使うため
import os
import random
import sys
import time
import pygame as pg


WIDTH = 1100  # ゲームウィンドウの幅
HEIGHT = 650  # ゲームウィンドウの高さ
NUM_OF_BOMBS = 5
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    オブジェクトが画面内or画面外を判定し，真理値タプルを返す関数
    引数：こうかとんや爆弾，ビームなどのRect
    戻り値：横方向，縦方向のはみ出し判定結果（画面内：True／画面外：False）
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:
        tate = False
    return yoko, tate


class Bird:
    """
    ゲームキャラクター（こうかとん）に関するクラス
    """
    delta = {  # 押下キーと移動量の辞書
        pg.K_UP: (0, -5),
        pg.K_DOWN: (0, +5),
        pg.K_LEFT: (-5, 0),
        pg.K_RIGHT: (+5, 0),
    }
    img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    img = pg.transform.flip(img0, True, False)  # デフォルトのこうかとん（右向き）
    imgs = {  # 0度から反時計回りに定義
        (+5, 0): img,  # 右
        (+5, -5): pg.transform.rotozoom(img, 45, 0.9),  # 右上
        (0, -5): pg.transform.rotozoom(img, 90, 0.9),  # 上
        (-5, -5): pg.transform.rotozoom(img0, -45, 0.9),  # 左上
        (-5, 0): img0,  # 左
        (-5, +5): pg.transform.rotozoom(img0, 45, 0.9),  # 左下
        (0, +5): pg.transform.rotozoom(img, -90, 0.9),  # 下
        (+5, +5): pg.transform.rotozoom(img, -45, 0.9),  # 右下
    }


    def __init__(self, xy: tuple[int, int]):
        """
        こうかとん画像Surfaceを生成する
        引数 xy：こうかとん画像の初期位置座標タプル
        """
        self.img = __class__.imgs[(+5, 0)]
        self.rct: pg.Rect = self.img.get_rect()
        self.rct.center = xy
        self.dire = (+5, 0)  # 追加４：こうかとんの向きを表すタプル（初期は右向き）

    def change_img(self, num: int, screen: pg.Surface):
        """
        こうかとん画像を切り替え，画面に転送する
        引数1 num：こうかとん画像ファイル名の番号
        引数2 screen：画面Surface
        """
        self.img = pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        screen.blit(self.img, self.rct)

    def update(self, key_lst: list[bool], screen: pg.Surface):
        """
        押下キーに応じてこうかとんを移動させる
        引数1 key_lst：押下キーの真理値リスト
        引数2 screen：画面Surface
        """
        sum_mv = [0, 0]
        for k, mv in __class__.delta.items():
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        self.rct.move_ip(sum_mv)
        if check_bound(self.rct) != (True, True):
            self.rct.move_ip(-sum_mv[0], -sum_mv[1])
        if not (sum_mv[0] == 0 and sum_mv[1] == 0):
            self.img = __class__.imgs[tuple(sum_mv)]
            self.dire = tuple(sum_mv)  # 追加４：向きを合計移動量で更新
        screen.blit(self.img, self.rct)


class Beam:
    """
    こうかとんが放つビームに関するクラス
    """
    def __init__(self, bird:"Bird"):
        """
        ビーム画像Surfaceを生成する
        引数 bird：ビームを放つこうかとん（Birdインスタンス）
        """
        # self.img = pg.image.load(f"fig/beam.png")
        # self.rct = self.img.get_rect()
        # self.rct.centery = bird.rct.centery
        # self.rct.left = bird.rct.right
        # self.vx, self.vy = +5, 0
        self.vx, self.vy = bird.dire  # 追加４：こうかとんが向いている方向を速度にする
        theta = math.atan2(-self.vy, self.vx)  # 追加４：直交座標(x, -y)から角度θ（ラジアン）へ
        angle = math.degrees(theta)  # 追加４：ラジアンから度に変換
        img = pg.image.load(f"fig/beam.png")
        self.img = pg.transform.rotozoom(img, angle, 1.0)  # 追加４：向きに合わせて回転
        self.rct = self.img.get_rect()
        # 追加４：こうかとんの前方（向いている側）にビームの中心を置く
        self.rct.centerx = bird.rct.centerx + bird.rct.width * self.vx // 5
        self.rct.centery = bird.rct.centery + bird.rct.height * self.vy // 5

    def update(self, screen: pg.Surface):
        """
        ビームを速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        if check_bound(self.rct) == (True, True):
            self.rct.move_ip(self.vx, self.vy)
            screen.blit(self.img, self.rct)    


class Bomb:
    """
    爆弾に関するクラス
    """
    def __init__(self, color: tuple[int, int, int], rad: int):
        """
        引数に基づき爆弾円Surfaceを生成する
        引数1 color：爆弾円の色タプル
        引数2 rad：爆弾円の半径
        """
        self.img = pg.Surface((2*rad, 2*rad))
        pg.draw.circle(self.img, color, (rad, rad), rad)
        self.img.set_colorkey((0, 0, 0))
        self.rct = self.img.get_rect()
        self.rct.center = random.randint(0, WIDTH), random.randint(0, HEIGHT)
        self.vx, self.vy = +5, +5

    def update(self, screen: pg.Surface):
        """
        爆弾を速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        yoko, tate = check_bound(self.rct)
        if not yoko:
            self.vx *= -1
        if not tate:
            self.vy *= -1
        self.rct.move_ip(self.vx, self.vy)
        screen.blit(self.img, self.rct)

class Score:  # 追加１
    """
    打ち落とした爆弾の数（スコア）を表示するクラス
    """
    def __init__(self):
        """
        スコア表示用のフォント，文字色，初期スコア，文字列Surfaceを設定する
        """
        self.fonto = pg.font.Font(None, 50)  # フォントの設定
        self.color = (0, 0, 255)  # 文字色（青）
        self.score = 0  # スコアの初期値
        self.img = self.fonto.render(f"Score: {self.score}", 0, self.color)
        self.rct = self.img.get_rect()
        self.rct.center = (100, HEIGHT - 50)  # 画面左下に配置

    def update(self, screen: pg.Surface):
        """
        現在のスコアの文字列Surfaceを作り直し，画面に転送する
        引数 screen：画面Surface
        """
        self.img = self.fonto.render(f"Score: {self.score}", 0, self.color)
        self.rct = self.img.get_rect()  # 文字数が変わると幅も変わるので取り直す
        self.rct.center = (100, HEIGHT - 50)  # 中心座標を指定の位置に合わせる
        screen.blit(self.img, self.rct)

class Explosion:  # 追加３
    """
    爆弾が撃ち落とされたときの爆発エフェクトに関するクラス
    """
    def __init__(self, bomb: "Bomb"):
        """
        爆発画像Surfaceのリスト，表示位置，表示時間を設定する
        引数 bomb：爆発した爆弾（Bombインスタンス）
        """
        img = pg.image.load("fig/explosion.gif")  # 元の爆発画像
        # 元の画像と，上下左右にflipした画像の2つをリストに格納
        self.imgs = [img, pg.transform.flip(img, True, True)]
        self.img = self.imgs[0]
        self.rct = self.img.get_rect()
        self.rct.center = bomb.rct.center  # 爆発した爆弾の中心座標に配置
        self.life = 50  # 爆発時間（50フレーム＝約1秒）

    def update(self, screen: pg.Surface):
        """
        爆発経過時間lifeを1減らし，lifeが正ならSurfaceを交互に切り替えて描画する
        引数 screen：画面Surface
        """
        self.life -= 1
        if self.life > 0:
            self.img = self.imgs[self.life // 10 % 2]  # 10フレームごとに画像を切り替え
            screen.blit(self.img, self.rct)

class Fire:  # 追加５
    """
    エンターキーを押している間，こうかとんの前方に出る火（赤い長方形）に関するクラス
    """
    def __init__(self, bird: "Bird"):
        """
        こうかとんの向きに合わせて，火の大きさと位置を設定する
        引数 bird：火を噴くこうかとん（Birdインスタンス）
        """
        sx, sy = bird.dire[0] // 5, bird.dire[1] // 5  # 向きを+1, 0, -1にする
        if sy == 0:  # 左右を向いているとき：横長
            w, h = 120, 40
        elif sx == 0:  # 上下を向いているとき：縦長
            w, h = 40, 120
        else:  # 斜めを向いているとき：正方形
            w, h = 80, 80
        self.rct = pg.Rect(0, 0, w, h)
        # こうかとんの端から，向いている側へ火の大きさの半分だけずらして置く
        self.rct.centerx = bird.rct.centerx + sx * (bird.rct.width // 2 + w // 2)
        self.rct.centery = bird.rct.centery + sy * (bird.rct.height // 2 + h // 2)

    def update(self, screen: pg.Surface):
        """
        火（赤い長方形）を画面に描画する
        引数 screen：画面Surface
        """
        pg.draw.rect(screen, (255, 0, 0), self.rct)

def main():
    pg.display.set_caption("たたかえ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))    
    bg_img = pg.image.load("fig/pg_bg.jpg")
    bird = Bird((300, 200))
    # bomb = Bomb((255, 0, 0), 10)
    bombs = [Bomb((255, 0, 0), 10) for _ in range(NUM_OF_BOMBS)]
    # beam = None  # ゲーム初期化時にはビームは存在しない
    beams = []  # 追加２：ビームを複数扱うための空のリスト
    score = Score()  # 追加１：Scoreインスタンスの生成
    explosions = []  # 追加３：Explosionインスタンス用の空のリスト
    clock = pg.time.Clock()
    tmr = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            if event.type == pg.KEYDOWN and event.key == pg.K_SPACE:
                # スペースキー押下でBeamクラスのインスタンス生成
                # beam = Beam(bird)
                beams.append(Beam(bird))  # 追加２：リストに追加           
        screen.blit(bg_img, [0, 0])

        for bomb in bombs:
            if bird.rct.colliderect(bomb.rct):
                # ゲームオーバー時に，こうかとん画像を切り替え，1秒間表示させる
                bird.change_img(8, screen)
                fonto = pg.font.Font(None, 80)
                txt = fonto.render("Game Over", True, (255, 0, 0))
                screen.blit(txt, [WIDTH//2-150, HEIGHT//2])
                pg.display.update()
                time.sleep(5)
                return

        for i, bomb in enumerate(bombs):
            for j, beam in enumerate(beams): # 追加２：ビームを1つずつ調べる
                if beam is not None:
                    if beam.rct.colliderect(bomb.rct):
                        explosions.append(Explosion(bomb))  # 追加３：爆発を生成してリストに追加
                        # beam = None
                        beams[j] = None  # 追加２：当たったビームをNoneにする
                        bombs[i] = None
                        score.score += 1  # 追加１：爆弾を撃ち落としたら1点アップ
                        bird.change_img(6, screen)
                        pg.display.update()
                        break  # 追加２：この爆弾は処理済みなので次の爆弾へ

        bombs = [bomb for bomb in bombs if bomb is not None]
        beams = [beam for beam in beams if beam is not None]  # 追加２：Noneを除く
        beams = [beam for beam in beams if check_bound(beam.rct) == (True, True)]  # 追加２：画面外を除く
        explosions = [ex for ex in explosions if ex.life > 0]  # 追加３：lifeが正のものだけ残す

        key_lst = pg.key.get_pressed()
        bird.update(key_lst, screen)
        if key_lst[pg.K_f]:  # 追加５：Fキーを押している間だけ火を噴く
            fire = Fire(bird)  # 追加５：その時点の向きと位置で火を作る
            fire.update(screen)  # 追加５：火を描画
            for i, bomb in enumerate(bombs):  # 追加５：火と爆弾の当たり判定
                if fire.rct.colliderect(bomb.rct):
                    explosions.append(Explosion(bomb))  # 追加５：爆発を生成
                    bombs[i] = None  # 追加５：爆弾をNoneにする
                    score.score += 1  # 追加５：1点アップ
            bombs = [bomb for bomb in bombs if bomb is not None]  # 追加５：Noneを除く
        # if beam is not None:
        for beam in beams:  # 追加２：ビームを1つずつ移動・描画
            beam.update(screen)  
        for bomb in bombs:
            bomb.update(screen)
        for ex in explosions:  # 追加３：爆発を描画
            ex.update(screen)
        score.update(screen)  # 追加１：スコアを描画
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
