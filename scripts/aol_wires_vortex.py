import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches


def wire_vortex_field(X, Y, x0, y0, current_dir=1, r_wire=0.42):
    """
    Вычисляет тангенциальное поле скоростей (аольный вихрь) вокруг сечения провода.
    current_dir = +1: ток направлен на наблюдателя (вихрь против часовой стрелки)
    current_dir = -1: ток направлен от наблюдателя (вихрь по часовой стрелке)
    """
    dx = X - x0
    dy = Y - y0
    r_sq = dx ** 2 + dy ** 2
    # Сглаживающее ядро для исключения деления на ноль в центре провода
    r_eff_sq = r_sq + 0.12

    vx = -current_dir * (dy / r_eff_sq)
    vy = current_dir * (dx / r_eff_sq)

    # Обнуляем внешний поток внутри тела самого проводника
    inside_mask = r_sq < (r_wire ** 2)
    vx = np.where(inside_mask, 0.0, vx)
    vy = np.where(inside_mask, 0.0, vy)

    return vx, vy


def simulate_wires(mode="same"):
    """
    Рассчитывает суммарный вихревой поток и градиент контактного давления
    для сонаправленных ('same') и встречных ('opposite') токов.
    """
    x = np.linspace(-4.5, 4.5, 240)
    y = np.linspace(-3.2, 3.2, 180)
    X, Y = np.meshgrid(x, y)

    x1, x2 = -1.35, 1.35
    y0 = 0.0
    r_wire = 0.42

    I1 = 1
    I2 = 1 if mode == "same" else -1

    vx1, vy1 = wire_vortex_field(X, Y, x1, y0, current_dir=I1, r_wire=r_wire)
    vx2, vy2 = wire_vortex_field(X, Y, x2, y0, current_dir=I2, r_wire=r_wire)

    vx = vx1 + vx2
    vy = vy1 + vy2

    # Фоновое изотропное давление среды Вселенной (P0 = 1.0)
    P0 = 1.0

    # Скалярное произведение потоков:
    # < 0 при встречном торможении слоев (сброс давления)
    # > 0 при сонаправленном нагнетании среды (расклинивающий вал плотности)
    flow_alignment = vx1 * vx2 + vy1 * vy2

    # Локализация зоны активного взаимодействия вокруг проводников
    proximity = np.exp(-((X / 2.6) ** 2 + (Y / 2.0) ** 2))
    pressure = P0 + 0.48 * proximity * np.tanh(flow_alignment * 1.6)

    return X, Y, vx, vy, pressure, (x1, x2, r_wire, I1, I2)


def draw_wire_cross_section(ax, x0, y0, r_wire, current_dir):
    """Отрисовывает поперечное сечение медного проводника и направление тока."""
    wire_circle = patches.Circle(
        (x0, y0), r_wire, facecolor="#d97736", edgecolor="black", linewidth=1.8, zorder=6
    )
    ax.add_patch(wire_circle)

    inner_bg = patches.Circle(
        (x0, y0), r_wire * 0.62, facecolor="white", edgecolor="black", linewidth=1.0, zorder=7
    )
    ax.add_patch(inner_bg)

    if current_dir == 1:
        # Ток на нас: точка в центре
        dot = patches.Circle((x0, y0), r_wire * 0.2, facecolor="black", zorder=8)
        ax.add_patch(dot)
    else:
        # Ток от нас: крестик
        d = r_wire * 0.36
        ax.plot([x0 - d, x0 + d], [y0 - d, y0 + d], color="black", linewidth=2.0, zorder=8)
        ax.plot([x0 - d, x0 + d], [y0 + d, y0 - d], color="black", linewidth=2.0, zorder=8)


def main():
    fig, axes = plt.subplots(1, 2, figsize=(15, 6.2), dpi=120)
    fig.patch.set_facecolor("#f7f7f7")

    configs = [
        ("same", "Сонаправленные токи (⊙ и ⊙)\nВстречное гашение потоков в зазоре → внешний прижим среды"),
        ("opposite", "Встречные токи (⊙ и ⊗)\nПопутное нагнетание среды в зазор → расклинивающий вал")
    ]

    for ax, (mode, title) in zip(axes, configs):
        X, Y, vx, vy, pressure, (x1, x2, r_wire, I1, I2) = simulate_wires(mode)

        # Цветовая карта относительного давления среды
        levels = np.linspace(0.55, 1.45, 42)
        cf = ax.contourf(X, Y, pressure, levels=levels, cmap="RdYlBu_r", extend="both")

        # Линии тока аольных вихрей
        ax.streamplot(
            X, Y, vx, vy, color="#222222", linewidth=0.85,
            density=1.4, arrowsize=1.1, arrowstyle="->"
        )

        # Отрисовка сечений проводов
        draw_wire_cross_section(ax, x1, 0.0, r_wire, I1)
        draw_wire_cross_section(ax, x2, 0.0, r_wire, I2)

        # Векторы результирующего механического давления на провода
        if mode == "same":
            # Внешний прижим внутрь
            ax.annotate(
                "", xy=(-1.85, 0.0), xytext=(-3.05, 0.0),
                arrowprops=dict(facecolor="#004488", edgecolor="white", width=5, headwidth=13, lw=1.2),
                zorder=9
            )
            ax.annotate(
                "", xy=(1.85, 0.0), xytext=(3.05, 0.0),
                arrowprops=dict(facecolor="#004488", edgecolor="white", width=5, headwidth=13, lw=1.2),
                zorder=9
            )
            ax.text(
                0.0, -1.45, "Зона сброса подпора\n(встречные слои, P < P₀)",
                color="#08306b", fontweight="bold", fontsize=9.5, ha="center",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.88, edgecolor="#2b5c8f"),
                zorder=9
            )
        else:
            # Внутренний расклинивающий вал наружу
            ax.annotate(
                "", xy=(-3.05, 0.0), xytext=(-1.85, 0.0),
                arrowprops=dict(facecolor="#990000", edgecolor="white", width=5, headwidth=13, lw=1.2),
                zorder=9
            )
            ax.annotate(
                "", xy=(3.05, 0.0), xytext=(1.85, 0.0),
                arrowprops=dict(facecolor="#990000", edgecolor="white", width=5, headwidth=13, lw=1.2),
                zorder=9
            )
            ax.text(
                0.0, -1.45, "Расклинивающий буфер\n(попутное нагнетание, P > P₀)",
                color="#67000d", fontweight="bold", fontsize=9.5, ha="center",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.88, edgecolor="#b83b3b"),
                zorder=9
            )

        ax.set_title(title, fontsize=11, fontweight="bold", pad=12)
        ax.set_xlim(-4.3, 4.3)
        ax.set_ylim(-3.0, 3.0)
        ax.set_aspect("equal")
        ax.set_xlabel("Координата X (поперечное сечение)", fontsize=9)
        ax.set_ylabel("Координата Y (поперечное сечение)", fontsize=9)

    cbar = fig.colorbar(cf, ax=axes.ravel().tolist(), shrink=0.82, pad=0.02)
    cbar.set_label("Относительное контактное давление среды (P / P₀)", fontsize=10, fontweight="bold")

    plt.suptitle(
        "Взаимодействие двух проводников с током в плотной среде (КТА): Сложение вихрей",
        fontsize=13, fontweight="bold", y=0.98
    )
    plt.savefig("aol_wires_vortex.png", dpi=150, bbox_inches="tight")
    plt.show()


if __name__ == "__main__":
    main()
