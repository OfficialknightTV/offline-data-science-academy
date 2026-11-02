using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Windows.Forms;

internal sealed class ToolLocationsWindow:Form {
    private readonly Dictionary<string,ComboBox> choices=new Dictionary<string,ComboBox>();
    internal string Python;
    internal ToolLocationsWindow(string currentPython) {
        Python=currentPython;Text="MBANI Academy — Tool locations";ClientSize=new Size(820,415);StartPosition=FormStartPosition.CenterParent;
        FormBorderStyle=FormBorderStyle.FixedDialog;MaximizeBox=false;Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Controls.Add(new Label{Text="Connect the tools already on your computer",Location=new Point(20,18),Size=new Size(780,38),Font=new Font("Segoe UI",17,FontStyle.Bold)});
        string[] ids={"python","vscode","git","spreadsheet"},labels={"Python environment","Visual Studio Code","Git","Calc or Excel"};
        for(int i=0;i<ids.Length;i++) {
            string id=ids[i];int y=78+i*57;
            Controls.Add(new Label{Text=labels[i],Location=new Point(20,y+5),Size=new Size(155,27)});
            ComboBox combo=new ComboBox{DropDownStyle=ComboBoxStyle.DropDown,Location=new Point(180,y),Size=new Size(500,30)};
            if(id=="python"){foreach(string path in LearningTools.LastCandidates)combo.Items.Add(path);combo.Text=currentPython??"";}
            else {
                if(LearningTools.LastInventory!=null)foreach(string path in LearningTools.LastInventory.Applications[id])combo.Items.Add(path);
                string selected;if(LearningTools.ActiveTools.TryGetValue(id,out selected))combo.Text=selected;
            }
            choices[id]=combo;Controls.Add(combo);
            Button browse=new Button{Text="Locate…",Location=new Point(690,y),Size=new Size(110,32)};
            browse.Click+=delegate{string found=id=="python"?SetupDialogs.ChoosePython(this,combo.Text):SetupDialogs.ChooseFile(this,combo.Text,"Locate "+id,"*.exe");if(found!=null)combo.Text=found;};Controls.Add(browse);
        }
        Button scan=new Button{Text="Scan another folder…",Location=new Point(20,325),Size=new Size(235,40)};
        scan.Click+=delegate{string folder=SetupDialogs.ChooseFolder(this,Environment.GetFolderPath(Environment.SpecialFolder.UserProfile));if(folder!=null){if(!LearningTools.ExtraSearchRoots.Contains(folder))LearningTools.ExtraSearchRoots.Add(folder);AcceptChoices();}};Controls.Add(scan);
        Button cancel=new Button{Text="Cancel",Location=new Point(535,325),Size=new Size(120,40)};cancel.Click+=delegate{DialogResult=DialogResult.Cancel;Close();};Controls.Add(cancel);
        Button use=new Button{Text="Use these locations",Location=new Point(665,325),Size=new Size(135,40)};use.Click+=delegate{AcceptChoices();};Controls.Add(use);
        SetupBrand.Apply(this);SetupBrand.Primary(use);
    }
    private void AcceptChoices() {
        foreach(KeyValuePair<string,ComboBox> pair in choices) {
            string path=pair.Value.Text.Trim();
            if(path!=""&&(!Path.IsPathRooted(path)||!File.Exists(path))){SetupDialogs.Show(this,"Choose an existing executable for "+pair.Key+".","Tool location",MessageBoxButtons.OK,MessageBoxIcon.Warning);return;}
            if(pair.Key=="python")Python=path==""?null:Path.GetFullPath(path);
            else if(path!="")LearningTools.PreferredTools[pair.Key]=Path.GetFullPath(path);else LearningTools.PreferredTools.Remove(pair.Key);
        }
        DialogResult=DialogResult.OK;Close();
    }
}
