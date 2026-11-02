using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Threading;
using System.Windows.Forms;

internal static class WindowsSetupProgram {
    [STAThread] private static int Main(string[] args) {
        Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
        string engine=null,destination=null,report=null;bool test=false;int count=1;
        try {
            for(int i=0;i<args.Length;i++) {
                if(args[i]=="--engine")engine=args[++i];else if(args[i]=="--default-dir")destination=args[++i];
                else if(args[i]=="--report")report=args[++i];else if(args[i]=="--test-mode")test=true;
                else if(args[i]=="--file-count")count=Int32.Parse(args[++i]);
                else throw new ArgumentException("Unknown setup option.");
            }
            if(String.IsNullOrEmpty(engine)||!File.Exists(engine)||String.IsNullOrEmpty(report))throw new ArgumentException("Run the MBANI Academy setup package to install the app.");
            using(SetupWindow window=new SetupWindow(engine,destination,report,test,count))Application.Run(window);
            return SetupWindow.Result;
        } catch(Exception error){SetupDialogs.Show(error.Message,"MBANI Academy setup",MessageBoxButtons.OK,MessageBoxIcon.Error);return 4;}
        finally{LearningTools.StopProbes();}
    }
}

internal sealed class SetupWindow:Form {
    internal static int Result=2;
    private readonly string engine,report;private readonly bool test;
    private readonly Panel page=new Panel();private readonly Label title=new Label(),description=new Label(),stepLabel=new Label();
    private readonly TextBox folder=new TextBox();private readonly Button back=new Button(),next=new Button(),cancel=new Button();
    private readonly ProgressBar progress=new ProgressBar();private readonly Label installStatus=new Label();
    private int step;private bool installing,finished;private string selectedFolder;
    private readonly int fileCount;
    internal SetupWindow(string executable,string destination,string reportPath,bool testMode,int expectedFiles) {
        engine=executable;report=reportPath;test=testMode;fileCount=Math.Max(1,expectedFiles);
        selectedFolder=String.IsNullOrEmpty(destination)?Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),@"Programs\MBANI Academy"):destination;
        Text="MBANI Academy Setup";Name="mbani-setup";ClientSize=new Size(900,560);MinimumSize=Size;MaximumSize=Size;
        StartPosition=FormStartPosition.CenterScreen;FormBorderStyle=FormBorderStyle.FixedDialog;MaximizeBox=false;
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Panel sidebar=new Panel{Location=new Point(0,0),Size=new Size(225,560)};
        string wordmark=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"setup-wordmark.png");
        if(File.Exists(wordmark)){Image image=Image.FromFile(wordmark);sidebar.Controls.Add(new PictureBox{Name="MBANI_WORDMARK",Image=image,SizeMode=PictureBoxSizeMode.Zoom,Location=new Point(18,35),Size=new Size(190,46)});Disposed+=delegate{image.Dispose();};}
        sidebar.Controls.Add(new Label{Text="ACADEMY\nFOR WINDOWS",Location=new Point(28,120),Size=new Size(175,60),Font=new Font("Segoe UI",13,FontStyle.Bold)});
        stepLabel.Location=new Point(28,235);stepLabel.Size=new Size(180,180);sidebar.Controls.Add(stepLabel);
        sidebar.Controls.Add(new Label{Text="Your skills.\nYour saved progress.",Location=new Point(28,470),Size=new Size(170,55)});Controls.Add(sidebar);
        title.Location=new Point(260,48);title.Size=new Size(610,68);title.Font=new Font("Segoe UI",23,FontStyle.Bold);Controls.Add(title);
        description.Location=new Point(263,128);description.Size=new Size(590,75);Controls.Add(description);
        page.Location=new Point(263,220);page.Size=new Size(590,230);Controls.Add(page);
        back.Text="Back";back.Name="setup-back";back.Location=new Point(263,490);back.Size=new Size(110,40);back.Click+=delegate{if(step>0){step--;Render();}};Controls.Add(back);
        cancel.Text="Cancel";cancel.Name="setup-cancel";cancel.Location=new Point(585,490);cancel.Size=new Size(110,40);cancel.Click+=delegate{Close();};Controls.Add(cancel);
        next.Text="Next";next.Name="setup-next";next.Location=new Point(710,490);next.Size=new Size(145,40);next.Click+=delegate{Advance();};Controls.Add(next);
        SetupBrand.Apply(this,false);SetupBrand.Primary(next);
        sidebar.BackColor=SetupBrand.Surface;foreach(Control child in sidebar.Controls)child.BackColor=SetupBrand.Surface;Render();
        FormClosing+=delegate(object sender,FormClosingEventArgs e){if(installing){e.Cancel=true;return;}if(!finished&&step>0&&SetupDialogs.Show(this,"Close setup? Saved progress and existing tools will be retained.","MBANI Academy setup",MessageBoxButtons.YesNo,MessageBoxIcon.Question)!=DialogResult.Yes)e.Cancel=true;};
    }
    private void Render() {
        page.Controls.Clear();back.Enabled=step>0&&!installing&&!finished;next.Enabled=true;cancel.Enabled=!installing;
        stepLabel.Text=(step==0?"●":"○")+"  Welcome\n\n"+(step==1?"●":"○")+"  Installation folder\n\n"+(step==2?"●":"○")+"  Detect and configure\n\n"+(step==3?"●":"○")+"  Install Academy";
        if(step==0){title.Text="Install MBANI Academy";description.Text="Learn on your PC, including offline. Setup will find your existing learning tools before offering downloads.";page.Controls.Add(new Label{Text="Existing Python environments, editors, Git and spreadsheet tools can be connected to the Academy.\n\nYour progress stays separate from the app. Updates retain it.\n\nEvery setup page uses the MBANI dark and silver theme.",AutoSize=false,Size=new Size(580,190)});next.Text="Next";}
        else if(step==1){title.Text="Choose your Academy folder";description.Text="The app, its configuration and any missing tools you choose to add will use this location.";folder.Text=selectedFolder;folder.Name="setup-location";folder.Location=new Point(0,12);folder.Size=new Size(580,30);page.Controls.Add(folder);Button browse=new Button{Text="Browse…",Location=new Point(0,60),Size=new Size(160,38)};browse.Click+=delegate{string chosen=SetupDialogs.ChooseFolder(this,folder.Text);if(chosen!=null)folder.Text=chosen;};page.Controls.Add(browse);Button useC=new Button{Text="Use C:\\MBANI Academy",Name="setup-use-c-drive",Location=new Point(180,60),Size=new Size(280,38)};useC.Click+=delegate{folder.Text=InstallLocation.OnC;};page.Controls.Add(useC);page.Controls.Add(new Label{Text="Learner data is saved separately. Existing tools remain in their own locations.",Location=new Point(0,120),Size=new Size(580,60)});next.Text="Find tools";}
        else if(step==2){title.Text="Detect and configure your tools";description.Text="Review detected locations, choose the Python environment to use and prepare only what is missing.";page.Controls.Add(new Label{Text="The tool review shows detected paths and package results. Add a search folder when you keep tools in a custom location.\n\nCore-only installation is available when you want to prepare advanced tools later.",Size=new Size(580,150)});next.Text="Review tools";}
        else if(step==3){title.Text=finished?"Your Academy is installed":"Installing MBANI Academy";description.Text=finished?"Open MBANI Academy from your desktop or Start menu. Your selected tool locations have been saved.":"Copying the Academy and saving its configuration. Your learner files remain separate.";progress.Location=new Point(0,15);progress.Size=new Size(580,20);progress.Style=ProgressBarStyle.Blocks;progress.Value=finished?100:0;page.Controls.Add(progress);installStatus.Location=new Point(0,62);installStatus.Size=new Size(580,145);page.Controls.Add(installStatus);next.Text=finished?"Finish":"Installing…";next.Enabled=finished;cancel.Visible=!finished;}
        SetupBrand.Style(page);SetupBrand.Primary(next);
    }
    private void Advance() {
        if(finished){Close();return;}
        if(step==0){step=1;Render();return;}
        if(step==1){try{selectedFolder=InstallLocation.Normalize(folder.Text);LearningTools.ManagedRoot=ManagedTools.NormalizeRoot(Path.Combine(selectedFolder,"Tools"));InstallLocation.CheckWritable(selectedFolder);folder.Text=selectedFolder;}catch(Exception error){SetupDialogs.Show(this,error.Message,"Choose an installation folder",MessageBoxButtons.OK,MessageBoxIcon.Error);return;}step=2;Render();}
        if(step==2) {
            using(DependencyWindow tools=new DependencyWindow(report,null)){if(tools.ShowDialog(this)!=DialogResult.OK)return;}
            StartInstall();
        }
    }
    private void StartInstall() {
        installing=true;step=3;Render();
        BackgroundWorker worker=new BackgroundWorker();worker.WorkerReportsProgress=true;worker.ProgressChanged+=delegate(object sender,ProgressChangedEventArgs e){progress.Value=Math.Max(0,Math.Min(100,e.ProgressPercentage));installStatus.Text="Copying Academy files…";};
        worker.DoWork+=delegate(object sender,DoWorkEventArgs e) {
            SetupReport readiness=LearningTools.Json.Deserialize<SetupReport>(File.ReadAllText(report));
            string arguments="/S"+(test?" /TESTMODE":"")+(!readiness.advanced_ready?" /COREONLY":"")+" /D="+selectedFolder;
            ProcessStartInfo info=new ProcessStartInfo(engine,arguments){UseShellExecute=false,CreateNoWindow=true,WindowStyle=ProcessWindowStyle.Hidden};
            info.EnvironmentVariables["ACADEMY_SETUP_REPORT"]=report;
            using(Process child=Process.Start(info)){Stopwatch elapsed=Stopwatch.StartNew();while(!child.WaitForExit(150)){if(elapsed.Elapsed.TotalSeconds>180){child.Kill();child.WaitForExit();throw new IOException("Installation took too long and was stopped. Check the selected folder before retrying.");}try{int copied=File.ReadAllLines(Path.Combine(selectedFolder,"install-progress.txt")).Length;worker.ReportProgress(Math.Min(99,copied*100/fileCount));}catch(IOException){}}if(child.ExitCode!=0)throw new IOException(child.ExitCode==2?"Close the running Academy launcher, then install again.":"Installation could not finish (code "+child.ExitCode+"). Choose a writable folder and retry.");}
            e.Result=readiness;
        };
        worker.RunWorkerCompleted+=delegate(object sender,RunWorkerCompletedEventArgs e){installing=false;if(e.Error!=null){Result=3;SetupDialogs.Show(this,e.Error.Message,"MBANI Academy setup",MessageBoxButtons.OK,MessageBoxIcon.Error);step=2;Render();return;}SetupReport ready=(SetupReport)e.Result;finished=true;Result=0;Render();int reused=ready.tools.Count(x=>x.state=="ready"&&x.origin=="Detected existing");string pending=String.Join(", ",ready.tools.Where(x=>x.advanced&&x.state!="ready").Select(x=>x.title));installStatus.Text="Connected existing tools: "+reused+".\n\n"+(pending==""?"All listed learning tools are ready.":"Advanced tools still pending: "+pending+".\nOpen Learning tools later to prepare them.");};
        worker.RunWorkerAsync();
    }
}
