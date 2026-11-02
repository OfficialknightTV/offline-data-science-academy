using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using System.Windows.Forms;

// App-owned message and path dialogs. Windows-owned UAC/SmartScreen remain
// controlled by Windows; no system theme or security setting is changed.
internal static class SetupDialogs {
    internal static DialogResult Show(string text){return Show(null,text,"MBANI Academy",MessageBoxButtons.OK,MessageBoxIcon.None,MessageBoxDefaultButton.Button1);}
    internal static DialogResult Show(string text,string caption){return Show(null,text,caption,MessageBoxButtons.OK,MessageBoxIcon.None,MessageBoxDefaultButton.Button1);}
    internal static DialogResult Show(string text,string caption,MessageBoxButtons buttons){return Show(null,text,caption,buttons,MessageBoxIcon.None,MessageBoxDefaultButton.Button1);}
    internal static DialogResult Show(string text,string caption,MessageBoxButtons buttons,MessageBoxIcon icon){return Show(null,text,caption,buttons,icon,MessageBoxDefaultButton.Button1);}
    internal static DialogResult Show(string text,string caption,MessageBoxButtons buttons,MessageBoxIcon icon,MessageBoxDefaultButton defaultButton){return Show(null,text,caption,buttons,icon,defaultButton);}
    internal static DialogResult Show(IWin32Window owner,string text){return Show(owner,text,"MBANI Academy",MessageBoxButtons.OK,MessageBoxIcon.None,MessageBoxDefaultButton.Button1);}
    internal static DialogResult Show(IWin32Window owner,string text,string caption){return Show(owner,text,caption,MessageBoxButtons.OK,MessageBoxIcon.None,MessageBoxDefaultButton.Button1);}
    internal static DialogResult Show(IWin32Window owner,string text,string caption,MessageBoxButtons buttons){return Show(owner,text,caption,buttons,MessageBoxIcon.None,MessageBoxDefaultButton.Button1);}
    internal static DialogResult Show(IWin32Window owner,string text,string caption,MessageBoxButtons buttons,MessageBoxIcon icon){return Show(owner,text,caption,buttons,icon,MessageBoxDefaultButton.Button1);}
    internal static DialogResult Show(IWin32Window owner,string text,string caption,MessageBoxButtons buttons,MessageBoxIcon icon,MessageBoxDefaultButton defaultButton) {
        using(Form dialog=Message(text,caption,buttons,icon,defaultButton))return owner==null?dialog.ShowDialog():dialog.ShowDialog(owner);
    }
    private static KeyValuePair<string,DialogResult>[] Choices(MessageBoxButtons buttons) {
        switch(buttons) {
            case MessageBoxButtons.OKCancel:return new[]{Pair("OK",DialogResult.OK),Pair("Cancel",DialogResult.Cancel)};
            case MessageBoxButtons.YesNo:return new[]{Pair("Yes",DialogResult.Yes),Pair("No",DialogResult.No)};
            case MessageBoxButtons.YesNoCancel:return new[]{Pair("Yes",DialogResult.Yes),Pair("No",DialogResult.No),Pair("Cancel",DialogResult.Cancel)};
            case MessageBoxButtons.RetryCancel:return new[]{Pair("Retry",DialogResult.Retry),Pair("Cancel",DialogResult.Cancel)};
            case MessageBoxButtons.AbortRetryIgnore:return new[]{Pair("Abort",DialogResult.Abort),Pair("Retry",DialogResult.Retry),Pair("Ignore",DialogResult.Ignore)};
            default:return new[]{Pair("OK",DialogResult.OK)};
        }
    }
    private static KeyValuePair<string,DialogResult> Pair(string text,DialogResult value){return new KeyValuePair<string,DialogResult>(text,value);}
    private static Form Message(string text,string caption,MessageBoxButtons buttons,MessageBoxIcon icon,MessageBoxDefaultButton defaultButton) {
        Form dialog=new Form{Text=caption??"MBANI Academy",ClientSize=new Size(640,260),StartPosition=FormStartPosition.CenterParent,FormBorderStyle=FormBorderStyle.FixedDialog,MaximizeBox=false,MinimizeBox=false,ShowInTaskbar=false};
        try{dialog.Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);}catch{}
        string message=text??"";if(message.Length>20000)message=message.Substring(0,20000);
        int measured=TextRenderer.MeasureText(message,new Font("Segoe UI",10),new Size(540,600),TextFormatFlags.WordBreak).Height;
        int bodyHeight=Math.Min(310,Math.Max(70,measured+16));dialog.ClientSize=new Size(640,bodyHeight+112);
        Label badge=new Label{Text=icon==MessageBoxIcon.Question?"?":icon==MessageBoxIcon.Error||icon==MessageBoxIcon.Warning?"!":"i",Font=new Font("Segoe UI",24,FontStyle.Regular),TextAlign=ContentAlignment.TopCenter,Location=new Point(18,22),Size=new Size(40,50)};
        TextBox body=new TextBox{Name="MBANI_DIALOG_MESSAGE",Text=message,ReadOnly=true,Multiline=true,BorderStyle=BorderStyle.None,TabStop=false,ScrollBars=measured>310?ScrollBars.Vertical:ScrollBars.None,Location=new Point(74,25),Size=new Size(540,bodyHeight)};
        dialog.Controls.Add(badge);dialog.Controls.Add(body);
        KeyValuePair<string,DialogResult>[] choices=Choices(buttons);
        int selected=Math.Min(choices.Length-1,defaultButton==MessageBoxDefaultButton.Button2?1:defaultButton==MessageBoxDefaultButton.Button3?2:0);
        List<Button> actions=new List<Button>();
        for(int i=0;i<choices.Length;i++) {
            Button action=new Button{Text=choices[i].Key,DialogResult=choices[i].Value,Size=new Size(100,37),Location=new Point(620-(choices.Length-i)*110,bodyHeight+58)};
            actions.Add(action);dialog.Controls.Add(action);
            if(choices[i].Value==DialogResult.Cancel)dialog.CancelButton=action;
        }
        dialog.AcceptButton=actions[selected];
        if(dialog.CancelButton==null)dialog.CancelButton=actions[choices.Length-1];
        dialog.FormClosing+=delegate{if(dialog.DialogResult==DialogResult.None)dialog.DialogResult=choices[choices.Length-1].Value;};
        SetupBrand.Apply(dialog);SetupBrand.Primary(actions[selected]);
        return dialog;
    }

    internal static string ChooseFolder(IWin32Window owner,string initial){return Pick(owner,initial,"Choose an Academy folder",true,null);}
    internal static string ChoosePython(IWin32Window owner,string initial){return Pick(owner,initial,"Choose a Python interpreter",false,"python.exe;python3.exe");}
    internal static string ChooseFile(IWin32Window owner,string initial,string title,string patterns){return Pick(owner,initial,title,false,patterns);}
    private static string Pick(IWin32Window owner,string initial,string title,bool folders,string patterns) {
        using(PathPicker picker=new PathPicker(initial,title,folders,patterns)) {
            DialogResult result=owner==null?picker.ShowDialog():picker.ShowDialog(owner);
            return result==DialogResult.OK?picker.SelectedPath:null;
        }
    }

    private sealed class PathEntry {
        internal string Path;internal bool Directory;
        public override string ToString(){return (Directory?"[Folder]  ":"          ")+System.IO.Path.GetFileName(Path.TrimEnd(System.IO.Path.DirectorySeparatorChar));}
    }
    private static List<PathEntry> Entries(string folder,bool folders,string patterns,out bool limited) {
        List<PathEntry> result=new List<PathEntry>();limited=false;
        foreach(string directory in Directory.EnumerateDirectories(folder).Take(513)) {
            if(result.Count>=512){limited=true;break;}
            try{if((File.GetAttributes(directory)&FileAttributes.ReparsePoint)==0)result.Add(new PathEntry{Path=directory,Directory=true});}catch{}
        }
        if(!folders && result.Count<512) {
            HashSet<string> seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach(string pattern in (patterns??"*").Split(';')) {
                if(String.IsNullOrWhiteSpace(pattern)||pattern.IndexOfAny(new[]{'\\','/',':'})>=0)continue;
                foreach(string file in Directory.EnumerateFiles(folder,pattern).Take(513)) {
                    if(result.Count>=512){limited=true;break;}
                    try{if((File.GetAttributes(file)&FileAttributes.ReparsePoint)==0&&seen.Add(file))result.Add(new PathEntry{Path=file});}catch{}
                }
            }
        }
        return result.OrderByDescending(x=>x.Directory).ThenBy(x=>System.IO.Path.GetFileName(x.Path),StringComparer.OrdinalIgnoreCase).ToList();
    }
    private sealed class PathPicker:Form {
        private readonly bool folders;private readonly string patterns;
        private readonly TextBox path=new TextBox();private readonly ListBox listing=new ListBox();private readonly Label status=new Label();private readonly ComboBox drives=new ComboBox();
        private string directory;internal string SelectedPath;
        internal PathPicker(string initial,string title,bool folders,string patterns) {
            this.folders=folders;this.patterns=patterns;Text=title;ClientSize=new Size(760,485);MinimumSize=new Size(700,510);StartPosition=FormStartPosition.CenterParent;KeyPreview=true;MaximizeBox=false;MinimizeBox=false;ShowInTaskbar=false;
            try{Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);}catch{}
            Controls.Add(new Label{Text=folders?"Select a folder, or type the full path. Setup creates a new final folder when needed.":"Select the existing file. Browsing does not change any application settings.",Location=new Point(18,18),Size=new Size(720,25),Anchor=AnchorStyles.Top|AnchorStyles.Left|AnchorStyles.Right});
            drives.DropDownStyle=ComboBoxStyle.DropDownList;drives.Location=new Point(18,54);drives.Size=new Size(120,29);
            foreach(DriveInfo drive in DriveInfo.GetDrives())drives.Items.Add(drive.Name);
            drives.SelectionChangeCommitted+=delegate{if(drives.SelectedItem!=null)Navigate(drives.SelectedItem.ToString());};Controls.Add(drives);
            path.Location=new Point(150,54);path.Size=new Size(480,29);path.Anchor=AnchorStyles.Top|AnchorStyles.Left|AnchorStyles.Right;
            path.KeyDown+=delegate(object sender,KeyEventArgs e){if(e.KeyCode==Keys.Enter){e.SuppressKeyPress=true;string typedPath=path.Text.Trim();if(Directory.Exists(typedPath))Navigate(typedPath);else Accept();}};Controls.Add(path);
            Button up=new Button{Text="Up",Location=new Point(642,51),Size=new Size(98,34),Anchor=AnchorStyles.Top|AnchorStyles.Right};
            up.Click+=delegate{try{DirectoryInfo parent=Directory.GetParent(directory);if(parent!=null)Navigate(parent.FullName);}catch(Exception error){status.Text=error.Message;}};Controls.Add(up);
            listing.Location=new Point(18,99);listing.Size=new Size(722,275);listing.Anchor=AnchorStyles.Top|AnchorStyles.Bottom|AnchorStyles.Left|AnchorStyles.Right;
            listing.SelectedIndexChanged+=delegate{PathEntry entry=listing.SelectedItem as PathEntry;if(entry!=null)path.Text=entry.Path;};
            listing.DoubleClick+=delegate{PathEntry entry=listing.SelectedItem as PathEntry;if(entry==null)return;if(entry.Directory)Navigate(entry.Path);else Accept();};Controls.Add(listing);
            status.Location=new Point(18,384);status.Size=new Size(720,38);status.Anchor=AnchorStyles.Bottom|AnchorStyles.Left|AnchorStyles.Right;Controls.Add(status);
            Button cancel=new Button{Text="Cancel",DialogResult=DialogResult.Cancel,Location=new Point(500,432),Size=new Size(110,36),Anchor=AnchorStyles.Bottom|AnchorStyles.Right};Controls.Add(cancel);CancelButton=cancel;
            Button choose=new Button{Text=folders?"Use this folder":"Select file",Location=new Point(620,432),Size=new Size(120,36),Anchor=AnchorStyles.Bottom|AnchorStyles.Right};choose.Click+=delegate{Accept();};Controls.Add(choose);AcceptButton=choose;
            KeyDown+=delegate(object sender,KeyEventArgs e){if(e.Alt&&e.KeyCode==Keys.Up){up.PerformClick();e.Handled=true;}};
            SetupBrand.Apply(this);SetupBrand.Primary(choose);
            string candidate=initial;
            try{if(String.IsNullOrWhiteSpace(candidate))candidate=Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);candidate=System.IO.Path.GetFullPath(candidate);if(File.Exists(candidate))candidate=System.IO.Path.GetDirectoryName(candidate);for(int i=0;i<32&&!Directory.Exists(candidate);i++){DirectoryInfo parent=Directory.GetParent(candidate);if(parent==null)break;candidate=parent.FullName;}}catch{candidate=Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);}
            Navigate(candidate);
            if(!String.IsNullOrWhiteSpace(initial))try{path.Text=System.IO.Path.GetFullPath(initial);}catch{}
        }
        private void Navigate(string folder) {
            try {
                string full=System.IO.Path.GetFullPath(folder);bool limited;List<PathEntry> entries=Entries(full,folders,patterns,out limited);
                directory=full;path.Text=full;listing.Items.Clear();foreach(PathEntry entry in entries)listing.Items.Add(entry);
                drives.SelectedItem=System.IO.Path.GetPathRoot(full);status.Text=limited?"Showing the first 512 entries. Type a more specific path to narrow the list.":"Double-click a folder to open it. Alt+Up returns to its parent.";
            } catch(Exception error){status.Text="Could not open that folder: "+error.Message;}
        }
        private void Accept() {
            try {
                string selected=System.IO.Path.GetFullPath(path.Text.Trim());
                if(folders) {
                    if(File.Exists(selected))throw new IOException("Choose a folder rather than a file.");
                    if(!Directory.Exists(selected)&&!Directory.Exists(System.IO.Path.GetDirectoryName(selected)))throw new IOException("The parent folder does not exist. Open an existing parent first.");
                } else {
                    if(!File.Exists(selected))throw new IOException("Choose an existing file.");
                    string name=System.IO.Path.GetFileName(selected);
                    bool matches=String.IsNullOrEmpty(patterns)||patterns.Split(';').Any(pattern=>Regex.IsMatch(name,"^"+Regex.Escape(pattern).Replace("\\*",".*").Replace("\\?",".")+"$",RegexOptions.IgnoreCase|RegexOptions.CultureInvariant));
                    if(!matches)throw new IOException("Choose a file matching "+patterns+".");
                }
                SelectedPath=selected;DialogResult=DialogResult.OK;Close();
            } catch(Exception error){status.Text=error.Message;}
        }
    }

    internal static int SelfTest(string report) {
        List<string> checks=new List<string>();Action<bool,string> require=delegate(bool value,string label){if(!value)throw new Exception(label);checks.Add(label);};
        using(Form window=new Form()) {
            TextBox edit=new TextBox();ComboBox combo=new ComboBox();combo.Items.Add("Existing Python");ListBox list=new ListBox();list.Items.Add("Folder");CheckBox check=new CheckBox();Button next=new Button();DataGridView grid=new DataGridView();grid.Columns.Add("name","Tool");ProgressBar progress=new ProgressBar();
            window.Controls.AddRange(new Control[]{edit,combo,list,check,next,grid,progress});SetupBrand.Apply(window);SetupBrand.Primary(next);
            require(window.BackColor==SetupBrand.Background&&window.ForeColor==SetupBrand.Text,"Setup background and text use the dark silver palette");
            require(edit.BackColor==SetupBrand.Surface&&edit.ForeColor==SetupBrand.Text,"Text fields keep dark backgrounds and readable text");
            require(combo.DrawMode==DrawMode.OwnerDrawFixed&&combo.BackColor==SetupBrand.Surface,"Interpreter dropdown draws dark items");
            require(list.DrawMode==DrawMode.OwnerDrawFixed&&list.BackColor==SetupBrand.Surface,"Folder lists draw dark items");
            require(grid.BackgroundColor==SetupBrand.Surface&&grid.DefaultCellStyle.SelectionBackColor==SetupBrand.Silver,"Tool grid uses dark rows and silver selection");
            require(next.BackColor==SetupBrand.Silver&&next.ForeColor==SetupBrand.Background,"Primary action is silver rather than amber");
            next.Enabled=false;require(next.BackColor==SetupBrand.Surface&&next.ForeColor==SetupBrand.Muted,"Disabled actions remain readable in the dark palette");
            int height=window.ClientSize.Height;SetupBrand.Apply(window);require(window.ClientSize.Height==height,"Repeated styling does not duplicate or shift the wordmark header");
        }
        using(Form message=Message("A dependency could not be configured.","MBANI setup",MessageBoxButtons.RetryCancel,MessageBoxIcon.Error,MessageBoxDefaultButton.Button2)) {
            require(message.BackColor==SetupBrand.Background&&((Button)message.AcceptButton).DialogResult==DialogResult.Cancel,"Error dialogs are dark and retain the requested safe default");
            require(((Button)message.CancelButton).DialogResult==DialogResult.Cancel,"Dialog Escape action cancels without confirming");
        }
        string area=System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),"MBANI-App-Tests","dark-dialog-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(area);Directory.CreateDirectory(System.IO.Path.Combine(area,"child"));File.WriteAllText(System.IO.Path.Combine(area,"python.exe"),"fixture only");File.WriteAllText(System.IO.Path.Combine(area,"unrelated.txt"),"keep");
        bool capped;List<PathEntry> found=Entries(area,false,"python.exe;python3.exe",out capped);
        require(found.Count==2&&found.Any(x=>x.Directory)&&found.Any(x=>!x.Directory&&x.Path.EndsWith("python.exe")),"Custom file browser includes folders and the requested interpreter only");
        require(File.ReadAllText(System.IO.Path.Combine(area,"unrelated.txt"))=="keep","Custom browsing does not alter unrelated files");
        File.WriteAllText(report,new JavaScriptSerializer().Serialize(new{passed=true,checks=checks,area=area,global_theme_changed=false,windows_security_ui_changed=false}));return 0;
    }
}
