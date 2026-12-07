import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches


def magnet_field(X, Y, x0, y0, polarity=1, length=1.6, width=0.7):
    """
    Вычисляет векторное поле скоростей (потока) среды вокруг одного магнита.
    polarity = +1: поток направлен слева направо (S -> N)
    polarity = -1: поток направлен справа налево (N <- S)
    """
    dx = X - x0
    dy = Y - y0

    # Координаты полюсов (торцов магнита)
    pole_offset = length / 2.0
    x_right = x0 + pole_offset
    x_left = x0 - pole_offset

    # Дипольно-вихревая аппроксимация течения плотной несжимаемой среды
    r_plus_sq = (X - x_right) ** 2 + dy ** 2 + 0.25
    r_minus_sq = (X - x_left) ** 2 + dy ** 2 + 0.25

    vx_ext = polarity * (
        (X - x_right) / (r_plus_sq ** 1.5) - (X - x_left) / (r_minus_sq ** 1.5)
    )
    vy_ext = polarity * (
        dy / (r_plus_sq ** 1.5) - dy / (r_minus_sq ** 1.5)
    )

    # Внутренний прокачивающий канал внутри тела магнита
    inside_mask = (np.abs(dx) <= pole_offset) & (np.abs(dy) <= width / 2.0)
    vx = np.where(inside_mask, polarity * 2.2, vx_ext)
    vy = np.where(inside_mask, 0.0, vy_ext)

    return vx, vy


def simulate_configuration(mode="N-S"):
    """
    Рассчитывает суммарный поток среды и распределение контактного давления
    для конфигураций 'N-S' (прижим) и 'N-N' (расклинивание).
    """
    x = np.linspace(-5.0, 5.0, 220)
    y = np.linspace(-3.5, 3.5, 160)
    X, Y = np.meshgrid(x, y)

    x1, x2 = -1.65, 1.65
    y0 = 0.0

    if mode == "N-S":
        # Оба магнита прокачивают среду вправо (+1)
        vx1, vy1 = magnet_field(X, Y, x1, y0, polarity=1)
        vx2, vy2 = magnet_field(X, Y, x2, y0, polarity=1)
    else:
        # Левый магнит гонит среду вправо (+1), правый — навстречу влево (-1)
        vx1, vy1 = magnet_field(X, Y, x1, y0, polarity=1)
        vx2, vy2 = magnet_field(X, Y, x2, y0, polarity=-1)

    vx = vx1 + vx2
    vy = vy1 + vy2
    speed = np.sqrt(vx ** 2 + vy ** 2)

    # Фоновое давление среды Вселенной (P0 = 1.0)
    P0 = 1.0

    # Вычисляем локальное уплотнение (дивергенцию встречного торможения в зазоре)
    gap_mask = np.exp(-((X / 0.85) ** 2 + (Y / 0.65) ** 2))

    if mode == "N-S":
        # Согласованный сквозной поток снижает поперечный зажим в зазоре
        pressure = P0 - 0.42 * gap_mask * np.tanh(speed)
    else:
        # Встречное столкновение потоков формирует расклинивающий вал высокой плотности
        head_on_collision = np.maximum(0.0, -(vx1 * vx2 + vy1 * vy2))
        pressure = P0 + 0.55 * gap_mask * (0.6 + np.tanh(head_on_collision * 3.0))

    return X, Y, vx, vy, pressure, (x1, x2)


def draw_magnet(ax, x_center, y_center, polarity=1, length=1.6, width=0.7):
    """Отрисовывает корпус магнита и маркировку полюсов S и N."""
    x_left = x_center - length / 2.0
    y_bottom = y_center - width / 2.0

    if polarity == 1:
        # Слева S (синий), справа N (красный)
        left_color, right_color = "#2b5c8f", "#b83b3b"
        left_label, right_label = "S", "N"
    else:
        # Слева N (красный), справа S (синий)
        left_color, right_color = "#b83b3b", "#2b5c8f"
        left_label, right_label = "N", "S"

    rect_left = patches.Rectangle(
        (x_left, y_bottom), length / 2.0, width,
        facecolor=left_color, edgecolor="black", linewidth=1.5, zorder=5
    )
    rect_right = patches.Rectangle(
        (x_center, y_bottom), length / 2.0, width,
        facecolor=right_color, edgecolor="black", linewidth=1.5, zorder=5
    )
    ax.add_patch(rect_left)
    ax.add_patch(rect_right)

    ax.text(
        x_center - length / 4.0, y_center, left_label,
        color="white", fontweight="bold", fontsize=12, ha="center", va="center", zorder=6
    )
    ax.text(
        x_center + length / 4.0, y_center, right_label,
        color="white", fontweight="bold", fontsize=12, ha="center", va="center", zorder=6
    )


def main():
    fig, axes = plt.subplots(1, 2, figsize=(15, 6.2), dpi=120)
    fig.patch.set_facecolor("#f7f7f7")

    configs = [
        ("N-S", "Режим N–S: Согласованный сквозной поток\n(Сброс давления в зазоре -> внешний прижим среды)"),
        ("N-N", "Режим N–N: Встречное столкновение вихрей\n(Расклинивающий буфер плотности -> раздвижение)")
    ]

    for ax, (mode, title) in zip(axes, configs):
        X, Y, vx, vy, pressure, (x1, x2) = simulate_configuration(mode)

        # Цветовая карта контактного давления среды
        levels = np.linspace(0.55, 1.55, 40)
        cf = ax.contourf(X, Y, pressure, levels=levels, cmap="RdYlBu_r", extend="both")

        # Линии тока среды (аольные вихри)
        ax.streamplot(
            X, Y, vx, vy, color="#222222", linewidth=0.85,
            density=1.35, arrowsize=1.1, arrowstyle="->"
        )

        # Отрисовка магнитов
        draw_magnet(ax, x1, 0.0, polarity=1)
        draw_magnet(ax, x2, 0.0, polarity=(1 if mode == "N-S" else -1))

        # Стрелки результирующего давления среды на магниты
        if mode == "N-S":
            # Внешний прижим внутрь
            ax.annotate(
                "", xy=(-2.55, 0.0), xytext=(-3.65, 0.0),
                arrowprops=dict(facecolor="#004488", edgecolor="white", width=5, headwidth=13, lw=1.2),
                zorder=7
            )
            ax.annotate(
                "", xy=(2.55, 0.0), xytext=(3.65, 0.0),
                arrowprops=dict(facecolor="#004488", edgecolor="white", width=5, headwidth=13, lw=1.2),
                zorder=7
            )
            ax.text(0.0, -1.15, "Зона сброса зажима\n(P < P₀)", color="#08306b",
                    fontweight="bold", fontsize=10, ha="center",
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.85, edgecolor="#2b5c8f"))
        else:
            # Внутренний расклинивающий вал наружу
            ax.annotate(
                "", xy=(-3.65, 0.0), xytext=(-2.55, 0.0),
                arrowprops=dict(facecolor="#990000", edgecolor="white", width=5, headwidth=13, lw=1.2),
                zorder=7
            )
            ax.annotate(
                "", xy=(3.65, 0.0), xytext=(2.55, 0.0),
                arrowprops=dict(facecolor="#990000", edgecolor="white", width=5, headwidth=13, lw=1.2),
                zorder=7
            )
            ax.text(0.0, -1.15, "Расклинивающий буфер\n(P > P₀)", color="#67000d",
                    fontweight="bold", fontsize=10, ha="center",
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.85, edgecolor="#b83b3b"))

        ax.set_title(title, fontsize=11, fontweight="bold", pad=12)
        ax.set_xlim(-4.8, 4.8)
        ax.set_ylim(-3.2, 3.2)
        ax.set_aspect("equal")
        ax.set_xlabel("Координата X (продольная ось)", fontsize=9)
        ax.set_ylabel("Координата Y (поперечный срез)", fontsize=9)

    cbar = fig.colorbar(cf, ax=axes.ravel().tolist(), shrink=0.82, pad=0.02)
    cbar.set_label("Относительное контактное давление среды (P / P₀)", fontsize=10, fontweight="bold")

    plt.suptitle(
        "Механика взаимодействия магнитов в плотной среде (КТА): Прижим против Расклинивания",
        fontsize=13, fontweight="bold", y=0.98
    )
    plt.savefig("aol_magnets_interaction.png", dpi=150, bbox_inches="tight")
    plt.show()


if __name__ == "__main__":
    main()
