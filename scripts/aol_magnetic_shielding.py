import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches


def base_magnet_vortex(X, Y, x0=-2.4, y0=0.0, length=1.5, width=0.75):
    """
    Вычисляет базовый вихревой поток плотной среды вокруг постоянного магнита (S -> N).
    """
    dx = X - x0
    dy = Y - y0
    pole_offset = length / 2.0
    x_right = x0 + pole_offset
    x_left = x0 - pole_offset

    r_plus_sq = (X - x_right) ** 2 + dy ** 2 + 0.28
    r_minus_sq = (X - x_left) ** 2 + dy ** 2 + 0.28

    vx_ext = (X - x_right) / (r_plus_sq ** 1.5) - (X - x_left) / (r_minus_sq ** 1.5)
    vy_ext = dy / (r_plus_sq ** 1.5) - dy / (r_minus_sq ** 1.5)

    inside_mask = (np.abs(dx) <= pole_offset) & (np.abs(dy) <= width / 2.0)
    vx = np.where(inside_mask, 2.3, vx_ext)
    vy = np.where(inside_mask, 0.0, vy_ext)

    return vx, vy


def simulate_shielding(shield_type="non_magnetic"):
    """
    Рассчитывает распределение аольного вихря при прохождении через:
    - 'non_magnetic': прозрачная для сдвига решётка (медь, пластик, дерево)
    - 'iron': магнитомягкий экран с обводным каналом шунтирования (железо)
    """
    x = np.linspace(-4.5, 5.5, 250)
    y = np.linspace(-3.2, 3.2, 180)
    X, Y = np.meshgrid(x, y)

    vx, vy = base_magnet_vortex(X, Y)

    # Геометрия вертикального экрана
    x_shield = -0.25
    thickness = 0.44
    half_t = thickness / 2.0
    half_h = 2.35

    in_plate = (np.abs(X - x_shield) <= half_t) & (np.abs(Y) <= half_h)
    behind_zone = (X > x_shield + half_t) & (np.abs(Y) <= half_h * 1.15)

    if shield_type == "non_magnetic":
        # Немагнитная решётка почти не перестраивает вихрь (слабое рассеяние ~5%)
        vx_res = np.where(in_plate, vx * 0.95, vx)
        vy_res = np.where(in_plate, vy * 0.95, vy)
    else:
        # Железный экран: атомные роторы разворачиваются вдоль пластины,
        # создавая низкоомное русло (шунт) для отвода потока вверх и вниз.
        # 1. Втягивание потока перед пластиной и в её толще
        approach_mask = np.exp(-(((X - (x_shield - 0.35)) / 0.65) ** 2 + (Y / 2.1) ** 2))
        vx_in = vx + 0.55 * approach_mask

        # 2. Внутри листа поток перенаправляется вдоль оси Y к краям экрана
        # Верхняя половина (Y > 0) отводит поток вверх, нижняя (Y < 0) — вниз
        shunt_vy = np.sign(Y) * (1.85 * np.exp(-((Y / 2.4) ** 2)) + 0.4)
        vx_plate = vx * 0.12
        vy_plate = vy + shunt_vy

        # 3. За экраном вихрь гасится (остаточное просачивание ~6%)
        shadow_weight = (
            0.5 * (1.0 + np.tanh((X - (x_shield + half_t)) / 0.25))
            * np.exp(-((Y / 2.25) ** 4))
        )

        vx_res = np.where(in_plate, vx_plate, vx_in * (1.0 - 0.93 * shadow_weight))
        vy_res = np.where(in_plate, vy_plate, vy * (1.0 - 0.93 * shadow_weight))

    vorticity_intensity = np.sqrt(vx_res ** 2 + vy_res ** 2)
    return X, Y, vx_res, vy_res, vorticity_intensity, (x_shield, thickness, half_h)


def draw_magnet(ax, x_center=-2.4, y_center=0.0, length=1.5, width=0.75):
    """Отрисовывает постоянный магнит."""
    x_left = x_center - length / 2.0
    y_bottom = y_center - width / 2.0

    rect_s = patches.Rectangle(
        (x_left, y_bottom), length / 2.0, width,
        facecolor="#2b5c8f", edgecolor="black", linewidth=1.5, zorder=6
    )
    rect_n = patches.Rectangle(
        (x_center, y_bottom), length / 2.0, width,
        facecolor="#b83b3b", edgecolor="black", linewidth=1.5, zorder=6
    )
    ax.add_patch(rect_s)
    ax.add_patch(rect_n)

    ax.text(x_center - length / 4.0, y_center, "S", color="white",
            fontweight="bold", fontsize=12, ha="center", va="center", zorder=7)
    ax.text(x_center + length / 4.0, y_center, "N", color="white",
            fontweight="bold", fontsize=12, ha="center", va="center", zorder=7)


def main():
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 6.4), dpi=120)
    fig.patch.set_facecolor("#f7f7f7")

    configs = [
        (
            "non_magnetic",
            "Немагнитный экран (медь / пластик / дерево)\nРешётка прозрачна для сдвига → вихрь свободно проходит сквозь лист",
            "#d9823b",
            "Немагнитный лист"
        ),
        (
            "iron",
            "Магнитомягкий экран (мягкое железо / пермаллой)\nПодвижные роторы отводят вихрь в обход → спокойная среда за экраном",
            "#5a6570",
            "Железный шунт"
        )
    ]

    for ax, (mode, title, plate_color, plate_label) in zip(axes, configs):
        X, Y, vx, vy, intensity, (x_shield, thickness, half_h) = simulate_shielding(mode)

        # Цветовая карта интенсивности вихревого сдвига среды
        levels = np.linspace(0.0, 1.35, 42)
        cf = ax.contourf(X, Y, intensity, levels=levels, cmap="YlGnBu", extend="max")

        # Линии тока аольного вихря
        ax.streamplot(
            X, Y, vx, vy, color="#1f1f1f", linewidth=0.85,
            density=1.45, arrowsize=1.05, arrowstyle="->"
        )

        # Отрисовка магнита
        draw_magnet(ax)

        # Отрисовка экрана
        plate = patches.Rectangle(
            (x_shield - thickness / 2.0, -half_h), thickness, half_h * 2.0,
            facecolor=plate_color, edgecolor="black", linewidth=1.6, alpha=0.88, zorder=5
        )
        ax.add_patch(plate)

        ax.text(
            x_shield, half_h + 0.25, plate_label,
            color="#222222", fontweight="bold", fontsize=9.5, ha="center", va="bottom", zorder=7
        )

        # Выделение защищаемой зоны справа от экрана
        protected_box = patches.Rectangle(
            (0.45, -1.85), 3.8, 3.7,
            facecolor="none", edgecolor=("#b83b3b" if mode == "non_magnetic" else "#1b7837"),
            linestyle="--", linewidth=1.6, zorder=6
        )
        ax.add_patch(protected_box)

        if mode == "non_magnetic":
            ax.text(
                2.35, 0.0, "Вихрь проникает в зону\n(сдвиг среды не погашен)",
                color="#8c1d1d", fontweight="bold", fontsize=9.5, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.35", facecolor="white", alpha=0.88, edgecolor="#b83b3b"),
                zorder=8
            )
        else:
            ax.text(
                2.35, 0.0, "Защищаемая зона\n(вихрь отведён по железу,\nсреда уравновешена)",
                color="#145a28", fontweight="bold", fontsize=9.5, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.35", facecolor="white", alpha=0.88, edgecolor="#1b7837"),
                zorder=8
            )

        ax.set_title(title, fontsize=10.8, fontweight="bold", pad=14)
        ax.set_xlim(-4.3, 5.2)
        ax.set_ylim(-3.1, 3.1)
        ax.set_aspect("equal")
        ax.set_xlabel("Координата X (направление к экрану)", fontsize=9)
        ax.set_ylabel("Координата Y (высота экрана)", fontsize=9)

    cbar = fig.colorbar(cf, ax=axes.ravel().tolist(), shrink=0.82, pad=0.02)
    cbar.set_label("Интенсивность вихревого потока аольной матрицы (|v| / v₀)", fontsize=10, fontweight="bold")

    plt.suptitle(
        "Механика магнитного экранирования в плотной среде (КТА): Прозрачность решётки против Шунтирования",
        fontsize=12.8, fontweight="bold", y=0.98
    )
    plt.savefig("aol_magnetic_shielding.png", dpi=150, bbox_inches="tight")
    plt.show()


if __name__ == "__main__":
    main()
