# -*- coding: ascii -*-
# Characteristic impedance of the 0.442 mm RF line vs copper thickness (HFSS wave-port Zo, Zpi).
# Cross-section: RO4003C h=0.203 mm, bottom ground, coplanar top ground beyond the gap,
# shield-via rows at +/-2.18 mm modelled as the PEC side walls of the box, PEC cover 3 mm above ground.
# Run: ansysedt.exe -ng -RunScriptAndExit line_z0.py   (ASCII-only path)
import ScriptEnv, os, time
ScriptEnv.Initialize("Ansoft.ElectronicsDesktop")
OUT = os.path.dirname(os.path.abspath(__file__))
LOG = open(os.path.join(OUT, "line_z0_log.txt"), "a")
def log(s):
    LOG.write(time.strftime("%H:%M:%S ") + s + "\n"); LOG.flush()

H = 0.203        # core
YW = 2.18        # shield-via row offset from line centre
ZTOP = 3.0       # cover height
L = 0.3          # line length (port Zo only depends on the 2D port mesh)
REFS = [0.01]   # max surface element on trace, grounds x3; [0.005] was run on L_t0/L_t18 as convergence check (<=0.04 ohm)
MASK_DK, MASK_TD, MASK_T = 3.8, 0.025, 0.015   # solder mask (assumed typical LPI): Dk, tand, thickness over copper

# tag, gap(mm), copper t(mm), width(mm), mask(0/1), substrate Dk
DONE = ()   # tags to skip when re-running part of the sweep
CASES = [
    ("L_t0",      1.6, 0.0005, 0.442, 0, 3.55),
    ("L_t18",     1.6, 0.018,  0.442, 0, 3.55),
    ("L_t38",     1.6, 0.0381, 0.442, 0, 3.55),
    ("L_t38_w417",1.6, 0.0381, 0.417, 0, 3.55),
    ("L_t38_w467",1.6, 0.0381, 0.467, 0, 3.55),
    ("L_t18_dk350",1.6, 0.018, 0.442, 0, 3.50),
    ("L_t38_dk350",1.6, 0.0381,0.442, 0, 3.50),
    ("Q_t18_mask",1.0, 0.018,  0.442, 1, 3.55),
    ("Q_t38_mask",1.0, 0.0381, 0.442, 1, 3.55),
    ("Q_t38_nomask",1.0,0.0381,0.442, 0, 3.55),
]

mm = lambda v: "%.5fmm" % v


def run(tag, gap, t, w, mask, dk, ref):
    oProject = oDesktop.NewProject()
    oProject.InsertDesign("HFSS", "line", "DrivenModal", "")
    oDesign = oProject.SetActiveDesign("line")
    oEditor = oDesign.SetActiveEditor("3D Modeler")
    oEditor.SetModelUnits(["NAME:Units Parameter", "Units:=", "mm", "Rescale:=", False])
    oDefs = oProject.GetDefinitionManager()
    oDefs.AddMaterial(["NAME:sub_ro4003c", "CoordinateSystemType:=", "Cartesian",
                       "permittivity:=", str(dk), "dielectric_loss_tangent:=", "0.0027"])
    oDefs.AddMaterial(["NAME:soldermask", "CoordinateSystemType:=", "Cartesian",
                       "permittivity:=", str(MASK_DK), "dielectric_loss_tangent:=", str(MASK_TD)])

    def attrs(name, mat, solve=True):
        return ["NAME:Attributes", "Name:=", name, "Flags:=", "", "Color:=", "(143 175 143)",
                "Transparency:=", 0.3, "PartCoordinateSystem:=", "Global", "UDMId:=", "",
                "MaterialValue:=", mat, "SurfaceMaterialValue:=", "\"\"", "SolveInside:=", solve,
                "IsMaterialEditable:=", True, "UseMaterialAppearance:=", False, "IsLightweight:=", False]

    def box(name, y0, z0, dy, dz, mat, solve=True):
        oEditor.CreateBox(["NAME:BoxParameters", "XPosition:=", "0mm", "YPosition:=", mm(y0), "ZPosition:=", mm(z0),
                           "XSize:=", mm(L), "YSize:=", mm(dy), "ZSize:=", mm(dz)], attrs(name, mat, solve))

    box("Air", -YW, 0, 2 * YW, ZTOP, "\"vacuum\"")
    box("Sub", -YW, 0, 2 * YW, H, "\"sub_ro4003c\"")
    g0 = w / 2 + gap
    box("Trace", -w / 2, H, w, t, "\"pec\"", False)
    box("GndL", -YW, H, YW - g0, t, "\"pec\"", False)
    box("GndR", g0, H, YW - g0, t, "\"pec\"", False)
    if mask:
        box("Mask", -YW, H, 2 * YW, t + MASK_T, "\"soldermask\"")
        oEditor.Subtract(["NAME:Selections", "Blank Parts:=", "Mask", "Tool Parts:=", "Trace,GndL,GndR"],
                         ["NAME:SubtractParameters", "KeepOriginals:=", True])
    for name, x in (("P1", 0.0), ("P2", L)):
        oEditor.CreateRectangle(["NAME:RectangleParameters", "IsCovered:=", True, "XStart:=", mm(x),
                                 "YStart:=", mm(-YW), "ZStart:=", "0mm", "Width:=", mm(2 * YW), "Height:=", mm(ZTOP),
                                 "WhichAxis:=", "X"], attrs(name, "\"vacuum\""))
    oM = oDesign.GetModule("MeshSetup")
    oM.AssignLengthOp(["NAME:LenTrace", "RefineInside:=", False, "Enabled:=", True, "Objects:=", ["Trace"],
                       "RestrictElem:=", False, "RestrictLength:=", True, "MaxLength:=", mm(ref)])
    oM.AssignLengthOp(["NAME:LenGnd", "RefineInside:=", False, "Enabled:=", True, "Objects:=", ["GndL", "GndR"],
                       "RestrictElem:=", False, "RestrictLength:=", True, "MaxLength:=", mm(ref * 3)])
    oB = oDesign.GetModule("BoundarySetup")
    for p in ("P1", "P2"):
        oB.AssignWavePort(["NAME:" + p, "Objects:=", [p], "NumModes:=", 1, "UseLineModeAlignment:=", False,
                           "DoDeembed:=", False, "RenormalizeAllTerminals:=", True,
                           ["NAME:Modes", ["NAME:Mode1", "ModeNum:=", 1, "UseIntLine:=", False, "CharImp:=", "Zpi"]],
                           "ShowReporterFilter:=", False, "ReporterFilter:=", [True], "UseAnalyticAlignment:=", False])
    oA = oDesign.GetModule("AnalysisSetup")
    oA.InsertSetup("HfssDriven", ["NAME:Setup1", "SolveType:=", "Single", "Frequency:=", "10GHz",
        "MaxDeltaS:=", 0.005, "UseMatrixConv:=", False, "MaximumPasses:=", 10, "MinimumPasses:=", 2,
        "MinimumConvergedPasses:=", 1, "PercentRefinement:=", 30, "IsEnabled:=", True, "BasisOrder:=", 1,
        "DoLambdaRefine:=", True, "DoMaterialLambda:=", True, "SetLambdaTarget:=", False, "Target:=", 0.3333,
        "UseMaxTetIncrease:=", False, "PortAccuracy:=", 0.2, "UseABCOnPort:=", False, "SetPortMinMaxTri:=", False,
        "UseDomains:=", False, "UseIterativeSolver:=", False, "SaveRadFieldsOnly:=", False, "SaveAnyFields:=", True])
    oA.InsertFrequencySweep("Setup1", ["NAME:Sweep1", "IsEnabled:=", True, "RangeType:=", "LinearStep",
        "RangeStart:=", "8GHz", "RangeEnd:=", "12GHz", "RangeStep:=", "2GHz", "Type:=", "Discrete",
        "SaveFields:=", False, "SaveRadFields:=", False])
    oProject.SaveAs(os.path.join(OUT, tag + ".aedt"), True)
    log("%s gap=%g t=%g w=%g mask=%d dk=%g validate=%s" % (tag, gap, t, w, mask, dk, oDesign.ValidateDesign()))
    oDesign.Analyze("Setup1")
    oR = oDesign.GetModule("ReportSetup")
    oR.CreateReport("zo", "Modal Solution Data", "Data Table", "Setup1 : Sweep1", [], ["Freq:=", ["All"]],
                    ["X Component:=", "Freq", "Y Component:=",
                     ["re(Zo(P1))", "im(Zo(P1))", "re(Gamma(P1))", "im(Gamma(P1))"]], [])
    oR.ExportToFile("zo", os.path.join(OUT, tag + "_zo.csv"))
    log("%s exported" % tag)
    oProject.Save()
    oDesktop.CloseProject(oProject.GetName())


for c in [c for c in CASES if c[0] not in DONE]:
  for ref in REFS:
    try:
        run(c[0] + "_m%d" % int(ref * 1000), c[1], c[2], c[3], c[4], c[5], ref)
    except Exception as e:
        log("%s FAILED: %s" % (c[0], e))
log("done")
LOG.close()
