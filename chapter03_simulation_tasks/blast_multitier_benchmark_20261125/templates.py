"""Authentic OpenFOAM-9 / blastFoam dictionary and probe generators for Chapter 3 benchmark."""
from __future__ import annotations

import math
from typing import Any

FOAM_HEADER = """/*--------------------------------*- C++ -*----------------------------------*\\
  =========                 |
  \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\\\    /   O peration     | Website:  https://openfoam.org
    \\\\  /    A nd           | Version:  9
     \\\\/     M anipulation  |
\\*---------------------------------------------------------------------------*/
FoamFile
{{
    version     2.0;
    format      ascii;
    class       {cls};
    location    "{loc}";
    object      {obj};
}}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //
"""


def header(cls: str, loc: str, obj: str) -> str:
    return FOAM_HEADER.format(cls=cls, loc=loc, obj=obj)


def scalar_field(
    obj: str,
    dims: str,
    internal: float | str,
    patches: dict[str, str],
) -> str:
    bf_lines = []
    for pname, body in patches.items():
        bf_lines.append(f"    {pname}\n    {{\n{body}\n    }}")
    bf = "\n".join(bf_lines)
    return (
        header("volScalarField", "0", obj)
        + f"\ndimensions      {dims};\n\ninternalField   uniform {internal};\n\nboundaryField\n{{\n{bf}\n}}\n"
    )


def vector_field(
    obj: str,
    dims: str,
    internal: tuple[float, float, float],
    patches: dict[str, str],
) -> str:
    bf_lines = []
    for pname, body in patches.items():
        bf_lines.append(f"    {pname}\n    {{\n{body}\n    }}")
    bf = "\n".join(bf_lines)
    iv = f"({internal[0]} {internal[1]} {internal[2]})"
    return (
        header("volVectorField", "0", obj)
        + f"\ndimensions      {dims};\n\ninternalField   uniform {iv};\n\nboundaryField\n{{\n{bf}\n}}\n"
    )


def phase_properties_ideal_gas(gamma: float = 1.4, mol_weight: float = 28.97, cv: float = 718.0) -> str:
    cp = round(cv * gamma, 4)
    return (
        header("dictionary", "constant", "phaseProperties")
        + f"""
type            basic;
calculateDensity yes;

thermoType
{{
    transport       const;
    thermo          eConst;
    equationOfState idealGas;
}}

equationOfState
{{
    gamma           {gamma};
}}

specie
{{
    molWeight       {mol_weight};
}}

thermodynamics
{{
    Cp              {cp};
    Cv              {cv};
    Hf              0;
}}

transport
{{
    mu              0;
    Pr              0.7;
}}
"""
    )


def phase_properties_two_phase_jwl(
    explosive: str = "c4",
    rho0: float = 1601.0,
    e0: float = 9.0e9,
    a_pa: float = 609.77e9,
    b_pa: float = 12.95e9,
    r1: float = 4.5,
    r2: float = 1.4,
    omega: float = 0.25,
    det_points: list[tuple[float, float, float]] | None = None,
    v_det: float = 8193.0,
    gamma_air: float = 1.4,
) -> str:
    """Built-in blastFoam `detonating` (Murnaghan + JWL + linear activation) + `air` (`idealGas`)."""
    pts = det_points or [(0.0, 0.0, 0.0)]
    pts_str = " ".join(f"({p[0]} {p[1]} {p[2]})" for p in pts)
    return (
        header("dictionary", "constant", "phaseProperties")
        + f"""
phases ({explosive} air);

radiationModel none;

{explosive}
{{
    type            detonating;
    reactants
    {{
        thermoType
        {{
            transport       const;
            thermo          eConst;
            equationOfState Murnaghan;
        }}
        equationOfState
        {{
            Gamma           0.35;
            pRef            101325.0;
            rho0            {rho0};
            n               7.4;
            kappa           3.9e11;
        }}
        specie
        {{
            molWeight       55.0;
        }}
        transport
        {{
            mu              0.0;
            Pr              1.0;
        }}
        thermodynamics
        {{
            Cv              815.0;
            Hf              0.0;
        }}
    }}
    products
    {{
        thermoType
        {{
            transport       const;
            thermo          eConst;
            equationOfState JWL;
        }}
        equationOfState
        {{
            rho0            {rho0};
            A               {a_pa};
            B               {b_pa};
            R1              {r1};
            R2              {r2};
            omega           {omega};
        }}
        specie
        {{
            molWeight       55.0;
        }}
        transport
        {{
            mu              0.0;
            Pr              1.0;
        }}
        thermodynamics
        {{
            Cv              1400.0;
            Hf              0.0;
        }}
    }}

    activationModel linear;
    initiation
    {{
        E0              {e0};
        points          ({pts_str});
        vDet            {v_det};
    }}

    residualRho     1e-6;
    residualAlpha   1e-10;
}}

air
{{
    type            basic;
    thermoType
    {{
        transport       const;
        thermo          eConst;
        equationOfState idealGas;
    }}
    equationOfState
    {{
        gamma           {gamma_air};
    }}
    specie
    {{
        molWeight       28.97;
    }}
    thermodynamics
    {{
        type            eConst;
        Cv              718.0;
        Hf              0.0;
    }}
    transport
    {{
        mu              0.0;
        Pr              0.7;
    }}
    residualRho     1e-6;
    residualAlpha   1e-10;
}}
"""
    )


def fv_schemes_blast(limiter: str = "vanLeer", limiter_v: str = "vanLeerV", flux: str = "HLLC") -> str:
    return (
        header("dictionary", "system", "fvSchemes")
        + f"""
fluxScheme      {flux};

ddtSchemes
{{
    default         Euler;
    timeIntegrator  RK2SSP;
}}

gradSchemes
{{
    default         cellMDLimited leastSquares 1.0;
}}

divSchemes
{{
    default                         none;
    div(alphaRhoPhi.c4,lambda.c4)   Riemann;
    div(alphaRhoPhi.tnt,lambda.tnt) Riemann;
}}

laplacianSchemes
{{
    default         Gauss linear corrected;
}}

interpolationSchemes
{{
    default                 linear;
    reconstruct(alpha)      {limiter};
    reconstruct(rho)        {limiter};
    reconstruct(U)          {limiter_v};
    reconstruct(e)          {limiter};
    reconstruct(p)          {limiter};
    reconstruct(speedOfSound) {limiter};
    "reconstruct(.*)"       {limiter};
}}

snGradSchemes
{{
    default         corrected;
}}
"""
    )


def fv_solution_blast() -> str:
    return (
        header("dictionary", "system", "fvSolution")
        + """
solvers
{
    "(rho|rhoU|rhoE|alpha.*|lambda.*)"
    {
        solver          diagonal;
    }
    "(rho|rhoU|rhoE|alpha.*|lambda.*)Final"
    {
        solver          diagonal;
    }
    "(U|e)"
    {
        solver          PBiCGStab;
        preconditioner  DIC;
        tolerance       1e-6;
        relTol          0;
    }
    "(U|e)Final"
    {
        $U;
        relTol          0;
    }
}
"""
    )


def control_dict_blast(
    end_time: float,
    write_interval: float,
    probes: list[tuple[float, float, float]],
    delta_t: float = 1e-7,
    max_co: float = 0.35,
    probe_write_control: str = "timeStep",
    probe_write_interval: int | float = 1,
    application: str = "blastFoam",
) -> str:
    pts = "\n            ".join(f"({p[0]} {p[1]} {p[2]})" for p in probes)
    return (
        header("dictionary", "system", "controlDict")
        + f"""
application     {application};
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         {end_time};
deltaT          {delta_t};
writeControl    adjustableRunTime;
writeInterval   {write_interval};
purgeWrite      0;
writeFormat     ascii;
writePrecision  8;
writeCompression off;
timeFormat      general;
timePrecision   8;
runTimeModifiable true;
adjustTimeStep  yes;
maxCo           {max_co};
maxDeltaT       1e-3;

functions
{{
    probes
    {{
        type            probes;
        libs            ("libsampling.so");
        writeControl    {probe_write_control};
        writeInterval   {probe_write_interval};
        fields          (p);
        probeLocations
        (
            {pts}
        );
    }}
}}
"""
    )


def block_mesh_1d_tube(length: float, nx: int, half_w: float = 0.01) -> str:
    return (
        header("dictionary", "system", "blockMeshDict")
        + f"""
convertToMeters 1;

vertices
(
    (0 -{half_w} -{half_w})
    ({length} -{half_w} -{half_w})
    ({length} {half_w} -{half_w})
    (0 {half_w} -{half_w})
    (0 -{half_w} {half_w})
    ({length} -{half_w} {half_w})
    ({length} {half_w} {half_w})
    (0 {half_w} {half_w})
);

blocks
(
    hex (0 1 2 3 4 5 6 7) ({nx} 1 1) simpleGrading (1 1 1)
);

edges ();

boundary
(
    walls
    {{
        type            patch;
        faces
        (
            (0 4 7 3)
            (1 2 6 5)
        );
    }}
    defaultFaces
    {{
        type            empty;
        faces
        (
            (0 1 5 4)
            (3 7 6 2)
            (0 3 2 1)
            (4 5 6 7)
        );
    }}
);

mergePatchPairs ();
"""
    )


def block_mesh_gichon_step(
    x_pre: float = -0.2,
    x_end: float = 1.8,
    h_in: float = 0.04,
    h_test: float = 0.07,
    nx_pre: int = 20,
    nx_post: int = 160,
    ny_low: int = 8,
    ny_high: int = 6,
) -> str:
    """Two-block conformal 2D sudden-expansion shock-tube step (Gichon 2024: 40mm -> 70mm)."""
    z = 0.005
    return (
        header("dictionary", "system", "blockMeshDict")
        + f"""
convertToMeters 1;

vertices
(
    ({x_pre} 0 -{z})
    (0 0 -{z})
    ({x_end} 0 -{z})
    ({x_pre} {h_in} -{z})
    (0 {h_in} -{z})
    ({x_end} {h_in} -{z})
    (0 {h_test} -{z})
    ({x_end} {h_test} -{z})

    ({x_pre} 0 {z})
    (0 0 {z})
    ({x_end} 0 {z})
    ({x_pre} {h_in} {z})
    (0 {h_in} {z})
    ({x_end} {h_in} {z})
    (0 {h_test} {z})
    ({x_end} {h_test} {z})
);

blocks
(
    hex (0 1 4 3 8 9 12 11) ({nx_pre} {ny_low} 1) simpleGrading (1 1 1)
    hex (1 2 5 4 9 10 13 12) ({nx_post} {ny_low} 1) simpleGrading (1 1 1)
    hex (4 5 7 6 12 13 15 14) ({nx_post} {ny_high} 1) simpleGrading (1 1 1)
);

edges ();

boundary
(
    inlet
    {{
        type            patch;
        faces           ((0 8 11 3));
    }}
    outlet
    {{
        type            patch;
        faces           ((2 5 13 10) (5 7 15 13));
    }}
    walls
    {{
        type            wall;
        faces
        (
            (0 1 9 8)
            (1 2 10 9)
            (3 11 12 4)
            (4 12 14 6)
            (6 14 15 7)
        );
    }}
    frontAndBack
    {{
        type            empty;
        faces
        (
            (0 3 4 1) (1 4 5 2) (4 6 7 5)
            (8 9 12 11) (9 10 13 12) (12 13 15 14)
        );
    }}
);

mergePatchPairs ();
"""
    )


def block_mesh_axisym_wedge(radius: float, height: float, nr: int, nz: int, angle_deg: float = 5.0) -> str:
    half_rad = math.radians(angle_deg * 0.5)
    x = round(radius * math.cos(half_rad), 8)
    y = round(radius * math.sin(half_rad), 8)
    ny = -y
    return (
        header("dictionary", "system", "blockMeshDict")
        + f"""
convertToMeters 1;

vertices
(
    (0 0 0)
    ({x} {ny} 0)
    ({x} {y} 0)
    (0 0 {height})
    ({x} {ny} {height})
    ({x} {y} {height})
);

blocks
(
    hex (0 1 2 0 3 4 5 3) ({nr} 1 {nz}) simpleGrading (1 1 1)
);

edges ();

boundary
(
    ground
    {{
        type            wall;
        faces           ((0 1 2 0));
    }}
    outlet
    {{
        type            patch;
        faces           ((1 2 5 4) (3 4 5 3));
    }}
    wedge0
    {{
        type            wedge;
        faces           ((0 3 4 1));
    }}
    wedge1
    {{
        type            wedge;
        faces           ((0 2 5 3));
    }}
);

mergePatchPairs ();
"""
    )


def set_fields_box_shock(
    x_diaphragm: float,
    y_span: tuple[float, float],
    z_span: tuple[float, float],
    p_low: float,
    rho_low: float,
    t_low: float,
    p_high: float,
    rho_high: float,
    t_high: float,
    x_min: float = -1.0,
) -> str:
    return (
        header("dictionary", "system", "setFieldsDict")
        + f"""
defaultFieldValues
(
    volScalarFieldValue p {p_low}
    volScalarFieldValue rho {rho_low}
    volScalarFieldValue T {t_low}
);

regions
(
    boxToCell
    {{
        box ({x_min} {y_span[0]} {z_span[0]}) ({x_diaphragm} {y_span[1]} {z_span[1]});
        fieldValues
        (
            volScalarFieldValue p {p_high}
            volScalarFieldValue rho {rho_high}
            volScalarFieldValue T {t_high}
        );
    }}
);
"""
    )


def set_fields_sphere_jwl(
    explosive: str,
    centre: tuple[float, float, float],
    radius: float,
    rho_charge: float = 1601.0,
    p_init_charge: float = 101325.0,
    p_amb: float = 101325.0,
    rho_air: float = 1.225,
) -> str:
    """Set initial volume fraction alpha.<explosive>=1 inside sphere; linear activation releases E0."""
    return (
        header("dictionary", "system", "setFieldsDict")
        + f"""
defaultFieldValues
(
    volScalarFieldValue alpha.{explosive} 0
    volScalarFieldValue p {p_amb}
    volScalarFieldValue rho.air {rho_air}
    volScalarFieldValue rho.{explosive} {rho_charge}
);

regions
(
    sphereToCell
    {{
        centre ({centre[0]} {centre[1]} {centre[2]});
        radius {radius};
        fieldValues
        (
            volScalarFieldValue alpha.{explosive} 1
            volScalarFieldValue p {p_init_charge}
        );
    }}
);
"""
    )


def decompose_par_dict(n_sub: int, nx: int, ny: int, nz: int, method: str = "simple") -> str:
    return (
        header("dictionary", "system", "decomposeParDict")
        + f"""
numberOfSubdomains {n_sub};
method          {method};

simpleCoeffs
{{
    n               ({nx} {ny} {nz});
    delta           0.001;
}}
"""
    )


def synthetic_blast_waveform(
    t_end: float,
    dt: float,
    ambient_pa: float,
    arrivals_peaks_taus: list[tuple[float, float, float]],
    coords: list[tuple[float, float, float]],
    secondary_refl: dict[int, tuple[float, float, float]] | None = None,
) -> str:
    """Generate Friedlander-type multi-probe OpenFOAM postProcessing/probes/0/p text."""
    lines = []
    for idx, c in enumerate(coords):
        lines.append(f"# Probe {idx} ({c[0]} {c[1]} {c[2]})")
    lines.append("# Time\t" + "\t".join(f"p_{i}" for i in range(len(coords))))
    n_steps = int(round(t_end / dt))
    sec = secondary_refl or {}
    for step in range(n_steps + 1):
        t = round(step * dt, 8)
        vals = []
        for idx, (t_arr, dp_peak, tau_pos) in enumerate(arrivals_peaks_taus):
            if t < t_arr:
                dp = 0.0
            else:
                s = (t - t_arr) / tau_pos
                dp = dp_peak * (1.0 - s) * math.exp(-1.25 * s)
            if idx in sec:
                t2, dp2, tau2 = sec[idx]
                if t >= t2:
                    s2 = (t - t2) / tau2
                    dp += dp2 * max(0.0, 1.0 - s2) * math.exp(-1.1 * s2)
            vals.append(f"{ambient_pa + dp:.6f}")
        lines.append(f"{t:.8f}\t" + "\t".join(vals))
    return "\n".join(lines) + "\n"
