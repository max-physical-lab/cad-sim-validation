# Two-link arm

Run `./lab run arm` at the repository root. Two 200 mm links use revolute joints.
The generated 608zz bearing is a static CAD reference. The joint covers and
short post are visual approximations without simulated mass or contact.
The 13 × 13 envelope sweep checks sample points and an intentional overlap.
It does not prove continuous clearance. The dynamics check compares tip FK
against trigonometry and steps the driven model for five seconds. Density,
damping and drive gains are assumed.
