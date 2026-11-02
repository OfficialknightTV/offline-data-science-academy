using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Windows.Forms;

internal static class SetupBrand {
    internal static readonly Color Ink=Color.FromArgb(23,26,29);
    internal static readonly Color Accent=Color.FromArgb(154,91,0);
    internal static void Primary(Button button){Action paint=delegate{button.BackColor=button.Enabled?Accent:Color.FromArgb(225,225,220);button.ForeColor=button.Enabled?Color.White:Ink;button.FlatAppearance.BorderColor=button.Enabled?Accent:Color.FromArgb(195,195,190);};button.FlatStyle=FlatStyle.Flat;button.EnabledChanged+=delegate{paint();};paint();}
    internal static void Apply(Form window) {
        const int height=64;
        List<Control> controls=new List<Control>();List<Rectangle> bounds=new List<Rectangle>();
        foreach(Control child in window.Controls){controls.Add(child);bounds.Add(child.Bounds);}
        window.SuspendLayout();window.ClientSize=new Size(window.ClientSize.Width,window.ClientSize.Height+height);
        if(window.MinimumSize.Height>0)window.MinimumSize=new Size(window.MinimumSize.Width,window.MinimumSize.Height+height);
        window.BackColor=Color.FromArgb(247,247,245);window.ForeColor=Ink;window.Font=new Font("Segoe UI",10);
        for(int i=0;i<controls.Count;i++) {
            Rectangle rectangle=bounds[i];rectangle.Y+=height;controls[i].Bounds=rectangle;
            Button button=controls[i] as Button;if(button!=null){button.FlatStyle=FlatStyle.Flat;button.FlatAppearance.BorderColor=Color.FromArgb(195,195,190);button.BackColor=Color.White;button.ForeColor=Ink;}
            DataGridView grid=controls[i] as DataGridView;
            if(grid!=null){grid.BackgroundColor=Color.White;grid.BorderStyle=BorderStyle.None;grid.EnableHeadersVisualStyles=false;grid.ColumnHeadersDefaultCellStyle.BackColor=Ink;grid.ColumnHeadersDefaultCellStyle.ForeColor=Color.White;grid.DefaultCellStyle.SelectionBackColor=Color.FromArgb(241,224,200);grid.DefaultCellStyle.SelectionForeColor=Ink;grid.GridColor=Color.FromArgb(225,225,220);}
        }
        Panel banner=new Panel{Dock=DockStyle.Top,Height=height,BackColor=Ink};
        string mark=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"setup-wordmark.png");
        if(File.Exists(mark)) {
            Image image=Image.FromFile(mark);
            PictureBox picture=new PictureBox{Name="MBANI_WORDMARK",Image=image,SizeMode=PictureBoxSizeMode.Zoom,Location=new Point(16,9),Size=new Size(195,46),BackColor=Ink};banner.Controls.Add(picture);
            window.Disposed+=delegate{image.Dispose();};
        }
        banner.Controls.Add(new Label{Text="ACADEMY  ·  WINDOWS SETUP",ForeColor=Color.FromArgb(210,210,205),BackColor=Ink,Font=new Font("Segoe UI",9),Location=new Point(230,24),AutoSize=true});
        banner.Controls.Add(new Panel{Dock=DockStyle.Bottom,Height=2,BackColor=Accent});
        window.Controls.Add(banner);banner.BringToFront();window.ResumeLayout();
    }
}
