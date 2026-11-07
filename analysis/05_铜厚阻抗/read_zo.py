# -*- coding: ascii -*-
# NOTE: only used for the first coarse-mesh run (results in r1_..._obsolete); line_z0.py now exports Zo itself.
# Re-open the solved line_z0 projects and export port Zo and Gamma of P1 to CSV (one file per case).
import ScriptEnv, os, time
ScriptEnv.Initialize("Ansoft.ElectronicsDesktop")
OUT = os.path.dirname(os.path.abspath(__file__))
LOG = open(os.path.join(OUT, "line_z0_log.txt"), "a")
def log(s):
    LOG.write(time.strftime("%H:%M:%S ") + s + "\n"); LOG.flush()

TAGS = ["L_t0", "L_t18", "L_t38", "L_t38_w417", "L_t38_w467", "L_t18_dk350", "L_t38_dk350",
        "Q_t18_mask", "Q_t38_mask", "Q_t38_nomask"]
for tag in TAGS:
    try:
        oProject = oDesktop.OpenProject(os.path.join(OUT, tag + ".aedt"))
        oDesign = oProject.SetActiveDesign("line")
        oR = oDesign.GetModule("ReportSetup")
        oR.CreateReport("zo", "Modal Solution Data", "Data Table", "Setup1 : Sweep1", [], ["Freq:=", ["All"]],
                        ["X Component:=", "Freq", "Y Component:=",
                         ["re(Zo(P1))", "im(Zo(P1))", "re(Gamma(P1))", "im(Gamma(P1))"]], [])
        fn = os.path.join(OUT, tag + "_zo.csv")
        oR.ExportToFile("zo", fn)
        log("%s zo exported" % tag)
        oDesktop.CloseProject(oProject.GetName())
    except Exception as e:
        log("%s zo FAILED: %s" % (tag, e))
log("zo done")
LOG.close()
