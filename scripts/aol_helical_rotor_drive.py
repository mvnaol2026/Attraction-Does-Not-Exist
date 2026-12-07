import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches

def simulate_helical_drive(
    n_spheres=18,
    r_sphere=0.25,
    helix_radius=0.32,
    helix_pitch=1.8,
    v_axial=2.5,
    r_rotor=0.55,
    n_blades=6,
    moment_of_inertia=0.08,
    damping=0.35,
    t_max=3.2,
    dt=0.002
):
    """
    Численно моделирует раскрутку поворотного узла (ротора) при прохождении
    мимо него цепочки плотно прижатых сфер по 3D-винтовой траектории (червячный привод).
    """
    t = np.arange(0, t_max, dt)
    n_steps = len(t)

    # Расстояние между центрами плотно упакованных сфер
    ds = 2.0 * r_sphere

    # Координаты центра ротора (расположен сбоку от оси винта по оси Y)
    y_rotor = helix_radius + r_sphere + r_rotor * 0.78
    z_rotor = 0.0

    # Угловой шаг лопастей ротора
    blade_angles_0 = np.linspace(0, 2 * np.pi, n_blades, endpoint=False)

    phi = np.zeros(n_steps)      # Угол поворота ротора (рад)
    omega = np.zeros(n_steps)    # Угловая скорость ротора (рад/с)
    torque_arr = np.zeros(n_steps)

    # Угол подъёма винтовой линии (угол атаки винта)
    helix_angle = np.arctan2(2 * np.pi * helix_radius, helix_pitch)
    # Тангенциальная составляющая скорости бугров винта в зоне контакта
    v_tangential = v_axial * np.sin(helix_angle)

    for i in range(1, n_steps):
        curr_t = t[i]
        curr_phi = phi[i - 1]
        curr_omega = omega[i - 1]

        # Положения центров сфер цепочки вдоль оси X (вдоль канала)
        s_positions = -2.5 + v_axial * curr_t - np.arange(n_spheres) * ds

        # Винтовая фаза каждой сферы (спиральный сдвиг по Y и Z)
        theta_helix = 2 * np.pi * (s_positions / helix_pitch)
        y_spheres = helix_radius * np.cos(theta_helix)
        z_spheres = helix_radius * np.sin(theta_helix)

        total_torque = 0.0

        # Проверяем геометрический контакт каждой сферы с лопастями ротора
        for idx in range(n_spheres):
            xs = s_positions[idx]
            ys = y_spheres[idx]
            zs = z_spheres[idx]

            # Учитываем только сферы в рабочей зоне зацепления около ротора
            if abs(xs) > (r_rotor + r_sphere + 0.2):
                continue

            # Текущие углы всех лопастей ротора (вращение в плоскости X-Z вокруг оси Y)
            blades_phi = curr_phi + blade_angles_0
            x_tips = r_rotor * np.cos(blades_phi)
            z_tips = z_rotor + r_rotor * np.sin(blades_phi)
            y_tips = np.full_like(x_tips, y_rotor - r_rotor * 0.35)

            for b in range(n_blades):
                # Вектор от центра сферы к зубу/лопасти ротора
                dx = x_tips[b] - xs
                dy = y_tips[b] - ys
                dz = z_tips[b] - zs
                dist = np.sqrt(dx**2 + dy**2 + dz**2)

                # Порог геометрического контакта (глубина зацепления выступов)
                contact_limit = r_sphere + 0.14
                if dist < contact_limit and dist > 1e-6:
                    penetration = contact_limit - dist
                    # Вектор радиуса лопасти от оси ротора (в плоскости X-Z)
                    rx = x_tips[b]
                    rz = z_tips[b] - z_rotor

                    # Винтовой поток сфер набегает по косой (компоненты vx и vz)
                    vx_eff = v_axial * np.cos(helix_angle)
                    vz_eff = v_tangential * np.cos(theta_helix[idx]) + v_tangential * 0.65

                    # Проекция нормального контактного удара на вращательный момент (r x F)
                    # За счёт винтового шага возникает однонаправленный крутящий момент
                    normal_force = 38.0 * penetration
                    lever_arm = (rx * vz_eff - rz * vx_eff) / (np.hypot(vx_eff, vz_eff) + 1e-6)
                    # Учитываем односторонний червячный подхват витка
                    worm_drive = np.abs(lever_arm) * np.sign(v_tangential) * 0.85 + lever_arm * 0.35
                    total_torque += normal_force * max(0.05, worm_drive)

        # Уравнение вращательной динамики ротора: I * d(omega)/dt = M_contact - c * omega
        alpha = (total_torque - damping * curr_omega) / moment_of_inertia
        omega[i] = curr_omega + alpha * dt
        phi[i] = curr_phi + omega[i] * dt
        torque_arr[i] = total_torque

    return t, np.degrees(phi), torque_arr, (n_spheres, r_sphere, helix_radius, helix_pitch)

def plot_helical_schematic(ax, n_spheres=18, r_sphere=0.25, helix_radius=0.32, helix_pitch=1.8):
    """Отрисовывает наглядную схему винтовой цепочки сфер и зубчатого ротора."""
    s = np.linspace(-2.2, 2.2, n_spheres)
    theta = 2 * np.pi * (s / helix_pitch)
    y_s = helix_radius * np.cos(theta)
    z_s = helix_radius * np.sin(theta)

    # Ось винтового канала
    ax.axhline(0, color="#666666", linestyle="--", linewidth=1.0, label="Ось винтового канала")
    ax.plot(s, y_s, color="#2b5c8f", linewidth=1.2, alpha=0.6)

    # Рисуем сферы цепочки с учётом глубины (координаты Z)
    order = np.argsort(z_s)
    for idx in order:
        shade = 0.55 + 0.45 * ((z_s[idx] + helix_radius) / (2 * helix_radius))
        circle = patches.Circle(
            (s[idx], y_s[idx]), r_sphere,
            facecolor=(0.18 * shade, 0.48 * shade, 0.78 * shade),
            edgecolor="#10253f", linewidth=1.1, zorder=3 + int(shade * 5)
        )
        ax.add_patch(circle)

    # Отрисовка ротора с лопастями сверху от канала
    y_rot = helix_radius + r_sphere + 0.42
    rotor_body = patches.Circle(
        (0.0, y_rot), 0.34, facecolor="#d97736", edgecolor="black", linewidth=1.5, zorder=6
    )
    ax.add_patch(rotor_body)

    for ang in np.linspace(0, 2 * np.pi, 6, endpoint=False) + 0.25:
        bx = 0.52 * np.cos(ang)
        by = y_rot + 0.52 * np.sin(ang)
        ax.plot([0.0, bx], [y_rot, by], color="#8c3b0c", linewidth=3.2, zorder=5)

    ax.annotate(
        "Винтовой ход бугристой цепочки", xy=(1.35, -0.58), xytext=(-1.65, -0.68),
        arrowprops=dict(arrowstyle="->", color="#10253f", lw=1.8),
        fontsize=9.5, fontweight="bold", color="#10253f"
    )
    ax.annotate(
        "Однонаправленная раскрутка ротора", xy=(0.55, y_rot + 0.25), xytext=(0.95, y_rot + 0.35),
        arrowprops=dict(arrowstyle="->", color="#990000", lw=1.8),
        fontsize=9.5, fontweight="bold", color="#990000"
    )

    ax.set_title("Кинематическая схема: червячный подхват ротора винтовой цепочкой сфер", fontsize=11, fontweight="bold")
    ax.set_xlim(-2.4, 2.6)
    ax.set_ylim(-0.95, 1.65)
    ax.set_aspect("equal")
    ax.set_xlabel("Продольная координата X (вдоль канала)", fontsize=9)
    ax.set_ylabel("Поперечная координата Y", fontsize=9)
    ax.grid(True, linestyle=":", alpha=0.5)

def main():
    t, phi_deg, torque, geom = simulate_helical_drive()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 8.2), dpi=120, gridspec_kw={"height_ratios": [1.05, 1.25]})
    fig.patch.set_facecolor("#f7f7f7")

    # Верхняя панель: схема механизма
    plot_helical_schematic(ax1, *geom)

    # Нижняя панель: график угла поворота и импульсов крутящего момента
    color_angle = "#084594"
    ax2.plot(t, phi_deg, color=color_angle, linewidth=2.5, label="Угол поворота ротора φ(t), град.")
    ax2.set_xlabel("Время прохождения цепочки t (усл. ед.)", fontsize=10)
    ax2.set_ylabel("Угол поворота ротора φ (градусы)", color=color_angle, fontsize=10, fontweight="bold")
    ax2.tick_params(axis="y", labelcolor=color_angle)
    ax2.grid(True, linestyle="--", alpha=0.55)

    # Вторая ось Y для отображения импульсов контактного крутящего момента от каждого шара
    ax2_twin = ax2.twinx()
    color_torque = "#cb181d"
    ax2_twin.fill_between(t, 0, torque, color=color_torque, alpha=0.22, label="Импульсы крутящего момента M(t)")
    ax2_twin.plot(t, torque, color=color_torque, linewidth=0.9, alpha=0.75)
    ax2_twin.set_ylabel("Контактный момент M(t) (усл. ед.)", color=color_torque, fontsize=10, fontweight="bold")
    ax2_twin.tick_params(axis="y", labelcolor=color_torque)

    # Отметка числа полных оборотов в конце прохода цепочки
    total_revs = phi_deg[-1] / 360.0
    ax2.annotate(
        f"Итоговый поворот: {phi_deg[-1]:.1f}° ({total_revs:.2f} оборота)",
        xy=(t[-1], phi_deg[-1]), xytext=(t[-1] * 0.52, phi_deg[-1] * 0.82),
        arrowprops=dict(arrowstyle="->", color=color_angle, lw=1.5),
        fontsize=10, fontweight="bold", color=color_angle,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=color_angle, alpha=0.9)
    )

    ax2.set_title("Расчёт угла поворота ротора φ(t) и импульсов контактного момента при винтовом ходе", fontsize=11, fontweight="bold")

    plt.tight_layout()
    plt.savefig("aol_helical_rotor_drive.png", dpi=150, bbox_inches="tight")
    plt.show()

if __name__ == "__main__":
    main()
