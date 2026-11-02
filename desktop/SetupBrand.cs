using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows.Forms;

// App-owned surfaces only: this never changes the Windows theme or security UI.
internal static class SetupBrand {
    internal static readonly Color Background=Color.FromArgb(16,18,21);
    internal static readonly Color Surface=Color.FromArgb(23,26,29);
    internal static readonly Color Raised=Color.FromArgb(34,38,43);
    internal static readonly Color Hover=Color.FromArgb(47,52,59);
    internal static readonly Color Silver=Color.FromArgb(216,218,221);
    internal static readonly Color Text=Color.FromArgb(243,244,246);
    internal static readonly Color Muted=Color.FromArgb(156,163,175);
    internal static readonly Color Border=Color.FromArgb(69,75,84);
    internal static readonly Color Ink=Background;
    internal static readonly Color Accent=Silver;
    private static readonly HashSet<Control> Styled=new HashSet<Control>();
    private static readonly HashSet<Button> Primaries=new HashSet<Button>();

    [DllImport("dwmapi.dll",PreserveSig=true)] private static extern int DwmSetWindowAttribute(IntPtr window,int attribute,ref int value,int bytes);
    [DllImport("uxtheme.dll",CharSet=CharSet.Unicode)] private static extern int SetWindowTheme(IntPtr window,string app,string id);
    [DllImport("user32.dll")] private static extern IntPtr SendMessage(IntPtr window,int message,IntPtr w,IntPtr l);
    private static int Colour(Color value){return value.R|(value.G<<8)|(value.B<<16);}

    internal static void DarkFrame(Form window) {
        if(!window.IsHandleCreated)return;
        try {
            int enabled=1;DwmSetWindowAttribute(window.Handle,20,ref enabled,4);
            int caption=Colour(Background);DwmSetWindowAttribute(window.Handle,35,ref caption,4);
            int text=Colour(Text);DwmSetWindowAttribute(window.Handle,36,ref text,4);
            int border=Colour(Border);DwmSetWindowAttribute(window.Handle,34,ref border,4);
        } catch(DllNotFoundException){}catch(EntryPointNotFoundException){}
    }

    private static void NativeTheme(Control control) {
        if(!control.IsHandleCreated)return;
        try {
            if(control is ProgressBar) {
                // Disabling visual styles on this one progress control makes
                // the documented progress colours take effect on Windows 10.
                SetWindowTheme(control.Handle,"","");
                SendMessage(control.Handle,0x0409,IntPtr.Zero,new IntPtr(Colour(Silver)));
                SendMessage(control.Handle,0x2001,IntPtr.Zero,new IntPtr(Colour(Surface)));
            } else if(control is TextBoxBase || control is ComboBox || control is TreeView || control is ListView || control is ListBox) {
                // Unsupported theme names fall back to the explicitly assigned
                // client colours below; they never alter another application.
                SetWindowTheme(control.Handle,"DarkMode_Explorer",null);
            }
        } catch(DllNotFoundException){}catch(EntryPointNotFoundException){}
    }

    private static void PaintButton(Button button) {
        bool primary=Primaries.Contains(button);
        button.UseVisualStyleBackColor=false;
        button.BackColor=button.Enabled?(primary?Silver:Raised):Surface;
        button.ForeColor=button.Enabled?(primary?Background:Text):Muted;
        button.FlatStyle=FlatStyle.Flat;
        button.FlatAppearance.BorderColor=button.Enabled?(primary?Silver:Border):Border;
        button.FlatAppearance.MouseOverBackColor=primary?Color.White:Hover;
        button.FlatAppearance.MouseDownBackColor=primary?Color.FromArgb(177,182,189):Border;
    }
    internal static void Primary(Button button) {
        Style(button);Primaries.Add(button);PaintButton(button);
    }

    internal static void Style(Control control) {
        bool first=Styled.Add(control);
        if(first) {
            control.Disposed+=delegate{Styled.Remove(control);Button old=control as Button;if(old!=null)Primaries.Remove(old);};
            control.HandleCreated+=delegate{NativeTheme(control);Form form=control as Form;if(form!=null)DarkFrame(form);};
            control.ControlAdded+=delegate(object sender,ControlEventArgs e){Style(e.Control);};
        }
        control.BackColor=control is TextBoxBase || control is ComboBox || control is ListBox || control is TreeView || control is ListView?Surface:Background;
        control.ForeColor=control.Enabled?Text:Muted;
        Form window=control as Form;
        if(window!=null){window.Font=new Font("Segoe UI",10);DarkFrame(window);}
        Button button=control as Button;
        if(button!=null) {
            PaintButton(button);
            if(first) {
                button.EnabledChanged+=delegate{PaintButton(button);};
                button.Paint+=delegate(object sender,PaintEventArgs e){
                    if(button.Enabled)return;
                    Rectangle box=button.ClientRectangle;
                    using(Brush fill=new SolidBrush(Surface))e.Graphics.FillRectangle(fill,box);
                    box.Width=Math.Max(0,box.Width-1);box.Height=Math.Max(0,box.Height-1);
                    using(Pen edge=new Pen(Border))e.Graphics.DrawRectangle(edge,box);
                    Rectangle label=button.ClientRectangle;label.Inflate(-5,-2);
                    TextRenderer.DrawText(e.Graphics,button.Text,button.Font,label,Muted,
                        TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter|TextFormatFlags.SingleLine|TextFormatFlags.EndEllipsis);
                };
            }
        }
        CheckBox check=control as CheckBox;
        if(check!=null){check.FlatStyle=FlatStyle.Flat;check.UseVisualStyleBackColor=false;check.ForeColor=Text;}
        RadioButton radio=control as RadioButton;
        if(radio!=null){radio.FlatStyle=FlatStyle.Flat;radio.UseVisualStyleBackColor=false;radio.ForeColor=Text;}
        LinkLabel link=control as LinkLabel;
        if(link!=null){link.LinkColor=Silver;link.ActiveLinkColor=Color.White;link.VisitedLinkColor=Muted;}
        TextBoxBase edit=control as TextBoxBase;
        if(edit!=null){edit.BackColor=Surface;edit.ForeColor=Text;}
        ComboBox combo=control as ComboBox;
        if(combo!=null) {
            combo.FlatStyle=FlatStyle.Flat;combo.DrawMode=DrawMode.OwnerDrawFixed;
            if(first)combo.DrawItem+=delegate(object sender,DrawItemEventArgs e){
                if(e.Index<0)return;
                bool selected=(e.State&DrawItemState.Selected)!=0&&(e.State&DrawItemState.ComboBoxEdit)==0;
                using(Brush fill=new SolidBrush(selected?Silver:Surface))e.Graphics.FillRectangle(fill,e.Bounds);
                TextRenderer.DrawText(e.Graphics,Convert.ToString(combo.Items[e.Index]),combo.Font,e.Bounds,selected?Background:Text,TextFormatFlags.Left|TextFormatFlags.VerticalCenter|TextFormatFlags.EndEllipsis);
                e.DrawFocusRectangle();
            };
        }
        ListBox list=control as ListBox;
        if(list!=null) {
            list.DrawMode=DrawMode.OwnerDrawFixed;list.BorderStyle=BorderStyle.FixedSingle;
            list.ItemHeight=Math.Max(25,TextRenderer.MeasureText("Ag",list.Font).Height+7);
            if(first)list.DrawItem+=delegate(object sender,DrawItemEventArgs e){
                if(e.Index<0)return;bool selected=(e.State&DrawItemState.Selected)!=0;
                using(Brush fill=new SolidBrush(selected?Silver:Surface))e.Graphics.FillRectangle(fill,e.Bounds);
                Rectangle label=e.Bounds;label.X+=7;label.Width-=10;
                TextRenderer.DrawText(e.Graphics,Convert.ToString(list.Items[e.Index]),list.Font,label,selected?Background:Text,TextFormatFlags.Left|TextFormatFlags.VerticalCenter|TextFormatFlags.EndEllipsis);
                e.DrawFocusRectangle();
            };
        }
        TreeView tree=control as TreeView;if(tree!=null){tree.LineColor=Border;tree.BorderStyle=BorderStyle.FixedSingle;}
        DataGridView grid=control as DataGridView;
        if(grid!=null) {
            grid.BackgroundColor=Surface;grid.BorderStyle=BorderStyle.None;grid.EnableHeadersVisualStyles=false;
            grid.GridColor=Border;grid.DefaultCellStyle.BackColor=Surface;grid.DefaultCellStyle.ForeColor=Text;
            grid.DefaultCellStyle.SelectionBackColor=Silver;grid.DefaultCellStyle.SelectionForeColor=Background;
            grid.AlternatingRowsDefaultCellStyle.BackColor=Color.FromArgb(27,30,35);
            grid.ColumnHeadersDefaultCellStyle.BackColor=Raised;grid.ColumnHeadersDefaultCellStyle.ForeColor=Text;
            grid.ColumnHeadersDefaultCellStyle.SelectionBackColor=Raised;grid.ColumnHeadersDefaultCellStyle.SelectionForeColor=Text;
            grid.RowHeadersDefaultCellStyle.BackColor=Raised;grid.RowHeadersDefaultCellStyle.ForeColor=Text;
            foreach(DataGridViewColumn column in grid.Columns){DataGridViewButtonColumn action=column as DataGridViewButtonColumn;if(action!=null)action.FlatStyle=FlatStyle.Flat;}
            if(first)grid.CellPainting+=delegate(object sender,DataGridViewCellPaintingEventArgs e){
                if(e.RowIndex<0 || e.ColumnIndex<0 || !(grid.Columns[e.ColumnIndex] is DataGridViewButtonColumn))return;
                string value=Convert.ToString(e.FormattedValue);
                using(Brush background=new SolidBrush(Surface))e.Graphics.FillRectangle(background,e.CellBounds);
                if(!String.IsNullOrEmpty(value)) {
                    Rectangle box=e.CellBounds;box.Inflate(-3,-3);
                    using(Brush fill=new SolidBrush(Raised))e.Graphics.FillRectangle(fill,box);
                    using(Pen edge=new Pen(Border))e.Graphics.DrawRectangle(edge,box);
                    TextRenderer.DrawText(e.Graphics,value,grid.Font,box,Silver,TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter|TextFormatFlags.EndEllipsis);
                }
                e.Handled=true;
            };
        }
        ProgressBar progress=control as ProgressBar;if(progress!=null){progress.ForeColor=Silver;progress.BackColor=Surface;}
        foreach(Control child in control.Controls)Style(child);
        if(control.Name=="MBANI_SETUP_BANNER" || control.Parent!=null&&control.Parent.Name=="MBANI_SETUP_BANNER")control.BackColor=Surface;
        if(control.Name=="MBANI_SILVER_RULE")control.BackColor=Border;
        NativeTheme(control);
    }

    internal static void Apply(Form window){Apply(window,true);}
    internal static void Apply(Form window,bool addBanner) {
        if(!addBanner || window.Controls.Find("MBANI_SETUP_BANNER",false).Length>0){Style(window);return;}
        const int height=64;
        List<Control> controls=new List<Control>();List<Rectangle> bounds=new List<Rectangle>();
        foreach(Control child in window.Controls){controls.Add(child);bounds.Add(child.Bounds);}
        window.SuspendLayout();window.ClientSize=new Size(window.ClientSize.Width,window.ClientSize.Height+height);
        if(window.MinimumSize.Height>0)window.MinimumSize=new Size(window.MinimumSize.Width,window.MinimumSize.Height+height);
        for(int i=0;i<controls.Count;i++){Rectangle rectangle=bounds[i];rectangle.Y+=height;controls[i].Bounds=rectangle;}
        Panel banner=new Panel{Name="MBANI_SETUP_BANNER",Dock=DockStyle.Top,Height=height};
        string mark=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"setup-wordmark.png");
        if(File.Exists(mark)) {
            Image image;using(Image source=Image.FromFile(mark))image=new Bitmap(source);
            PictureBox picture=new PictureBox{Name="MBANI_WORDMARK",Image=image,SizeMode=PictureBoxSizeMode.Zoom,Location=new Point(16,9),Size=new Size(195,46)};banner.Controls.Add(picture);
            window.Disposed+=delegate{image.Dispose();};
        }
        banner.Controls.Add(new Label{Text="ACADEMY  ·  WINDOWS SETUP",Font=new Font("Segoe UI",9),Location=new Point(230,24),AutoSize=true});
        Panel line=new Panel{Name="MBANI_SILVER_RULE",Dock=DockStyle.Bottom,Height=1};banner.Controls.Add(line);
        window.Controls.Add(banner);banner.BringToFront();Style(window);banner.BackColor=Surface;
        foreach(Control child in banner.Controls)child.BackColor=Surface;
        line.BackColor=Border;window.ResumeLayout();
    }
}
