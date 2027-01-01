// Old Flurry | Native x64 HoloNet reader. Uses only the two local RCDATA resources.
// No network, web content, arbitrary command execution or game account access.
#include <windows.h>
#include <windowsx.h>
#include <commctrl.h>
#include <shlwapi.h>
#include <gdiplus.h>
#include <richedit.h>
#include <algorithm>
#include <string>
#include <vector>
#include <memory>
#include <cwctype>
#include <utility>
#include <cstring>
#pragma comment(lib,"comctl32.lib")
#pragma comment(lib,"gdiplus.lib")
#pragma comment(lib,"shlwapi.lib")
namespace HoloPanel {
using S=std::wstring;
constexpr wchar_t panelClass[]=L"OldFlurry.HoloNet.Reader.1";
constexpr wchar_t const* tabs[]={L"All",L"Places",L"Legacy",L"Expeditions",L"Theme Parks",L"Heroics",L"Space",L"Factions",L"Battles",L"Supplies",L"Quests",L"Guides",L"Items"};
constexpr int tabCount=sizeof(tabs)/sizeof(tabs[0]);
constexpr COLORREF bg=RGB(6,16,27),card=RGB(11,28,43),nav=RGB(8,21,34),line=RGB(33,63,79),
cyan=RGB(106,233,242),white=RGB(237,246,252),muted=RGB(156,186,204),gold=RGB(255,204,134),sel=RGB(19,64,79);
struct Resource {BYTE const* ptr=nullptr; DWORD size=0;
 explicit Resource(int id){
  HMODULE exe=GetModuleHandleW(nullptr);HRSRC res=FindResourceW(exe,MAKEINTRESOURCEW(id),RT_RCDATA);
  if(res){size=SizeofResource(exe,res);ptr=static_cast<BYTE const*>(LockResource(LoadResource(exe,res)));}
 }
};
S folded(S const& value){
 S s; s.reserve(value.size());
 for(wchar_t c:value){
  if(c==L'\''||c==0x2019)continue;
  if(c>=L'A'&&c<=L'Z')c+=32;
  if((c>=L'a'&&c<=L'z')||(c>=L'0'&&c<=L'9')||(c>=192&&iswalnum(c)))s+=c;
  else if(!s.empty() && s.back()!=L' ')s+=L' ';
 }
 if(!s.empty()&&s.back()==L' ')s.pop_back();
 return s;
}
struct Record { S f[8],name,index; unsigned mask=1; };
struct View { S query; int tab=0,pos=0,first=0; };
struct Panel {
 HWND w=nullptr,search=nullptr,detail=nullptr;
 HFONT font[5]={};
 HBRUSH brush=CreateSolidBrush(card);
 ULONG_PTR token=0;
 IStream* stream=nullptr;
 Gdiplus::Bitmap* art=nullptr;
 HMODULE rich=nullptr;
 std::vector<Record> data;
 std::vector<int> hits;
 int counts[tabCount]={};
 std::vector<View> past;
 View view;
 RECT back{},box{},reset{},copy{},category[tabCount]={},list{},content{};
 int top=0,row=0,visible=0,navW=0,mid=0,width=0,height=0;
 bool quiet=false;
 double scale=1;
 int px(int i)const{return static_cast<int>(i*scale+.5);}
 HFONT make(int n,int weight){
  return CreateFontW(-px(n),0,0,0,weight,FALSE,FALSE,FALSE,DEFAULT_CHARSET,OUT_DEFAULT_PRECIS,CLIP_DEFAULT_PRECIS,CLEARTYPE_QUALITY,DEFAULT_PITCH,L"Segoe UI");
 }
 ~Panel(){
  delete art;if(stream)stream->Release();if(token)Gdiplus::GdiplusShutdown(token);
  for(auto f:font)if(f)DeleteObject(f);
  if(brush)DeleteObject(brush);
  if(rich)FreeLibrary(rich);
 }
 bool load(){
  Resource lib(27401),banner(27402);
  if(!lib.ptr||!lib.size||lib.size>32*1024*1024)return false;
  auto b=reinterpret_cast<char const*>(lib.ptr);
  int size=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,b,lib.size,nullptr,0);
  if(size<=0)return false;
  S all(size,0);
  if(!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,b,lib.size,all.data(),size))return false;
  size_t p=0;
  while(p<all.size()){
   Record rec;
   for(int j=0;j<8;j++){
    auto end=all.find_first_of(L"\t\n",p);
    if(end==S::npos)end=all.size();
    if(j<7 && (end>=all.size()||all[end]!=L'\t'))return false;
    if(j==7 && end<all.size() && all[end]!=L'\n')return false;
    rec.f[j]=all.substr(p,end-p);
    p=end+1;
   }
   if(rec.f[0].empty()||rec.f[7].empty())return false;
   S groups=L","+rec.f[2]+L",";
   for(int j=1;j<tabCount;j++)if(groups.find(S(L",")+tabs[j]+L",")!=S::npos)rec.mask|=1u<<j;
   for(int j=0;j<tabCount;j++)if(rec.mask&(1u<<j))counts[j]++;
   rec.name=folded(rec.f[0]);
   rec.index=folded(rec.f[0]+L" "+rec.f[1]+L" "+rec.f[2]+L" "+rec.f[3]+L" "+rec.f[4]+L" "+rec.f[6]+L" "+rec.f[7]);
   data.push_back(std::move(rec));
  }
  Gdiplus::GdiplusStartupInput options;
  if(banner.ptr && Gdiplus::GdiplusStartup(&token,&options,nullptr)==Gdiplus::Ok){
   stream=SHCreateMemStream(banner.ptr,banner.size);
   if(stream)art=Gdiplus::Bitmap::FromStream(stream,FALSE);
   if(art && art->GetLastStatus()!=Gdiplus::Ok){delete art;art=nullptr;}
  }
  return !data.empty();
 }
 Record const* current()const{return hits.empty()?nullptr:&data[hits[view.pos]];}
 void position(){
  view.pos=std::clamp(view.pos,0,std::max(0,int(hits.size())-1));
  if(view.pos<view.first)view.first=view.pos;
  if(view.pos>=view.first+visible)view.first=view.pos-visible+1;
  view.first=std::clamp(view.first,0,std::max(0,int(hits.size())-visible));
 }
 void reader(){
  position();
  Record const* r=current();
  S text;
  struct Run {LONG a,b; COLORREF color; int points; bool bold;};
  std::vector<Run> runs;
  auto add=[&](S const& s,COLORREF color,int pt,bool bold){
   LONG start=LONG(text.size());text+=s;text+=L'\r';
   runs.push_back({start,LONG(text.size()),color,pt,bold});
  };
  if(r){
   add(r->f[1]+(r->f[3].empty()?L"":L"   /   "+r->f[3]),cyan,10,true);
   add(r->f[0],white,16,true);
   add(L"",white,6,false);
   if(!r->f[4].empty()){add(r->f[4],gold,10,true);add(L"",white,6,false);}
   S const& body=r->f[7];size_t start=0;
   while(start<body.size()){
    auto end=body.find(L'\v',start);
    S part=body.substr(start,end-start);
    bool heading=part.compare(0,3,L"## ")==0;
    add(heading?part.substr(3):part,heading?cyan:RGB(211,227,236),part.empty()?6:11,heading);
    if(end==S::npos)break;start=end+1;
   }
  }else{
   add(L"No results",white,16,true);add(L"",white,6,false);
   add(L"Try a shorter name, a planet, or another tab. Choose Clear to see the whole library.",muted,11,false);
  }
  SendMessageW(detail,WM_SETREDRAW,FALSE,0);
  SetWindowTextW(detail,text.c_str());
  int const dpi=GetDeviceCapsForWindow();
  for(auto const& x:runs){
   SendMessageW(detail,EM_SETSEL,x.a,x.b);
   CHARFORMAT2W cf={};cf.cbSize=sizeof(cf);
   cf.dwMask=CFM_COLOR|CFM_BOLD|CFM_SIZE|CFM_FACE;
   cf.dwEffects=x.bold?CFE_BOLD:0;cf.crTextColor=x.color;
   cf.yHeight=MulDiv(px(x.points*20),96,dpi);
   wcscpy_s(cf.szFaceName,L"Segoe UI");
   SendMessageW(detail,EM_SETCHARFORMAT,SCF_SELECTION,reinterpret_cast<LPARAM>(&cf));
  }
  SendMessageW(detail,EM_SETSEL,0,0);
  SendMessageW(detail,WM_VSCROLL,SB_TOP,0);
  SendMessageW(detail,EM_EMPTYUNDOBUFFER,0,0);
  SendMessageW(detail,WM_SETREDRAW,TRUE,0);
  InvalidateRect(detail,nullptr,TRUE);InvalidateRect(w,nullptr,FALSE);
 }
 int GetDeviceCapsForWindow(){
  HDC dc=GetDC(w);int dpi=GetDeviceCaps(dc,LOGPIXELSY);ReleaseDC(w,dc);return std::max(1,dpi);
 }
 void filter(){
  hits.clear();
  S needle=folded(view.query);
  std::vector<S> terms;
  for(size_t p=0;p<needle.size();){
   size_t e=needle.find(L' ',p);
   terms.push_back(needle.substr(p,e-p));if(e==S::npos)break;p=e+1;
  }
  std::vector<int> bucket[5];
  for(int i=0;i<int(data.size());++i){
   auto const& r=data[i];
   if(!(r.mask&(1u<<view.tab)))continue;
   bool keep=true,title=true;
   for(auto const& term:terms){
    if(r.index.find(term)==S::npos){keep=false;break;}
    if(r.name.find(term)==S::npos)title=false;
   }
   if(!keep)continue;
   int score=needle.empty()?0:r.name==needle?0:r.name.find(needle)==0?1:title?2:!r.f[4].empty()?3:4;
   bucket[score].push_back(i);
  }
  for(auto const& v:bucket)hits.insert(hits.end(),v.begin(),v.end());
  reader();
 }
 void remember(){
  if(past.size()>49)past.erase(past.begin());
  past.push_back(view);
 }
 void jump(View const& v){
  KillTimer(w,1);view=v;quiet=true;SetWindowTextW(search,view.query.c_str());quiet=false;filter();
 }
 void goBack(){if(!past.empty()){View old=past.back();past.pop_back();jump(old);}}
 void go(int pos){
  if(hits.empty())return;
  pos=std::clamp(pos,0,int(hits.size())-1);
  if(pos!=view.pos){remember();view.pos=pos;reader();}
 }
 void input(){
  wchar_t str[161]={};GetWindowTextW(search,str,161);
  if(view.query==str)return;
  if(view.query.empty())remember();
  view.query=str;view.first=view.pos=0;filter();
 }
 void changeTab(int id){
  input();if(id==view.tab)return;
  remember();view.tab=id;view.first=view.pos=0;filter();
 }
 void layout(){
  RECT r={};GetClientRect(w,&r);width=r.right;height=r.bottom;
  int gap=px(12),pad=px(18);
  navW=px(162);mid=std::min(navW+px(343),navW+(width-navW)*43/100);
  top=std::min(px(137),std::max(px(93),height-px(433)));
  int y=top-px(44);
  back={pad,y,pad+px(81),top-px(10)};
  box={back.right+gap,y,width-pad-px(94),top-px(10)};
  reset={box.right+gap,y,width-pad,top-px(10)};
  MoveWindow(search,box.left+px(72),y+px(5),box.right-box.left-px(72)-gap,px(25),TRUE);
  for(int i=0;i<tabCount;i++){
   category[i]={0,top+(height-top)*i/tabCount,navW,top+(height-top)*(i+1)/tabCount};
  }
  row=px(54);
  list={navW,top+px(34),mid,height};
  visible=std::max(1,int((list.bottom-list.top)/row));
  content={mid+pad,top+pad,width-gap,height-px(66)};
  copy={mid+pad,height-px(52),width-pad,height-px(13)};
  MoveWindow(detail,content.left,content.top,std::max(1L,content.right-content.left),std::max(1L,content.bottom-content.top),TRUE);
  position();InvalidateRect(w,nullptr,FALSE);
 }
 bool copied=false;
 void copyText(){
  auto r=current();if(!r)return;
  S value=r->f[4];
  if(value.empty()&&!r->f[5].empty()&&r->f[5][0]==L'/')value=L"https://example.invalid"+r->f[5];
  if(value.empty())value=r->f[0];
  if(!OpenClipboard(w))return;
  size_t bytes=(value.size()+1)*sizeof(wchar_t);
  HGLOBAL mem=GlobalAlloc(GMEM_MOVEABLE,bytes);
  if(mem){
   void* p=GlobalLock(mem);
   if(p){
    std::memcpy(p,value.c_str(),bytes);GlobalUnlock(mem);
    if(EmptyClipboard()&&SetClipboardData(CF_UNICODETEXT,mem)){mem=nullptr;copied=true;SetTimer(w,2,1600,nullptr);}
   }
   if(mem)GlobalFree(mem);
  }
  CloseClipboard();InvalidateRect(w,&copy,FALSE);
 }
 void paint(){
  PAINTSTRUCT ps={};HDC screen=BeginPaint(w,&ps);
  if(width<=0||height<=0){EndPaint(w,&ps);return;}
  HDC dc=CreateCompatibleDC(screen);HBITMAP bitmap=CreateCompatibleBitmap(screen,width,height);
  auto old=SelectObject(dc,bitmap);
  auto solid=[&](RECT r,COLORREF color){SetDCBrushColor(dc,color);FillRect(dc,&r,static_cast<HBRUSH>(GetStockObject(DC_BRUSH)));};
  auto label=[&](S const& s,RECT r,COLORREF color,int f,bool center=false){
   SetTextColor(dc,color);SelectObject(dc,font[f]);
   DrawTextW(dc,s.c_str(),int(s.size()),&r,DT_VCENTER|DT_SINGLELINE|DT_END_ELLIPSIS|DT_NOPREFIX|(center?DT_CENTER:DT_LEFT));
  };
  SetBkMode(dc,TRANSPARENT);
  solid({0,0,width,height},bg);
  if(art){
   Gdiplus::Graphics g(dc);
   g.SetInterpolationMode(Gdiplus::InterpolationModeHighQualityBilinear);
   int h=std::min(int(art->GetHeight()),int(art->GetWidth())*top/width);
   g.DrawImage(art,Gdiplus::Rect(0,0,width,top),0,(int(art->GetHeight())-h)/2,art->GetWidth(),h,Gdiplus::UnitPixel);
  }
  int gap=px(12);
  label(L"HoloNet",{px(18),0,px(174),back.top},white,3);
  label(L"OLD FLURRY    /    FIELD GUIDE",{px(183),0,width-gap,back.top},cyan,2);
  solid(back,card);label(L"‹  Back",back,past.empty()?muted:white,1,true);
  solid(box,card);solid({box.left,box.bottom-2,box.right,box.bottom},cyan);
  label(L"Search",{box.left+gap,box.top,box.left+px(68),box.bottom},cyan,1);
  solid(reset,card);label(L"Clear",reset,white,1,true);
  solid({0,top,navW,height},nav);solid({mid,top,width,height},card);
  for(int i=0;i<tabCount;i++){
   RECT r=category[i];
   if(i==view.tab){solid(r,sel);solid({0,r.top,px(4),r.bottom},cyan);}
   label(tabs[i],{gap,r.top,navW-px(48),r.bottom},i==view.tab?cyan:white,1);
   label(std::to_wstring(counts[i]),{navW-px(46),r.top,navW-2,r.bottom},muted,2,true);
  }
  label(std::to_wstring(hits.size())+L" RESULTS",{navW+gap,top,mid,list.top},gold,2);
  label(L"↑ ↓",{mid-px(48),top,mid,list.top},muted,1,true);
  for(int i=0;i<visible&&i+view.first<int(hits.size());i++){
   int n=view.first+i;auto const& record=data[hits[n]];
   int y=list.top+row*i;
   if(view.pos==n)solid({navW,y,mid,y+row},sel);
   solid({navW,y+row-1,mid,y+row},line);
   label(record.f[0],{navW+gap,y+px(4),mid-gap,y+px(29)},view.pos==n?cyan:white,1);
   label(record.f[1],{navW+gap,y+px(27),mid-gap,y+row-px(3)},muted,0);
  }
  if(hits.empty())label(L"No matches",{navW+gap,list.top,mid,list.top+row},muted,1);
  if(int(hits.size())>visible){
   const int span=list.bottom-list.top;
   const int thumb=std::max(px(14),span*visible/int(hits.size()));
   int start=list.top+(span-thumb)*view.first/(int(hits.size())-visible);
   solid({mid-px(4),start,mid,start+thumb},cyan);
  }
  auto r=current();
  if(r){
   solid(copy,cyan);
   label(copied?L"Copied":!r->f[4].empty()?L"Copy waypoint":!r->f[5].empty()?L"Copy guide link":L"Copy title",copy,bg,4,true);
  }
  BitBlt(screen,0,0,width,height,dc,0,0,SRCCOPY);
  SelectObject(dc,old);DeleteObject(bitmap);DeleteDC(dc);EndPaint(w,&ps);
 }
};
static bool key(Panel* p,WPARAM k){
 if(k==VK_ESCAPE){PostMessageW(p->w,WM_CLOSE,0,0);return true;}
 if(k=='F' && (GetKeyState(VK_CONTROL)&0x8000)){SetFocus(p->search);SendMessageW(p->search,EM_SETSEL,0,-1);return true;}
 if(k==VK_TAB){SetFocus(GetFocus()==p->search?p->detail:p->search);return true;}
 if(k==VK_LEFT && (GetKeyState(VK_MENU)&0x8000)){p->goBack();return true;}
 if(GetFocus()==p->detail)return false;
 if(k==VK_RETURN){p->input();SetFocus(p->detail);return true;}
 if(k==VK_UP||k==VK_DOWN||k==VK_NEXT||k==VK_PRIOR){
  p->input();p->go(p->view.pos+((k==VK_UP||k==VK_PRIOR)?-1:1)*((k==VK_NEXT||k==VK_PRIOR)?p->visible:1));return true;
 }
 return false;
}
static LRESULT CALLBACK child(HWND h,UINT m,WPARAM a,LPARAM l,UINT_PTR,DWORD_PTR user){
 auto* p=reinterpret_cast<Panel*>(user);
 try{
  if((m==WM_KEYDOWN||m==WM_SYSKEYDOWN)&&key(p,a))return 0;
  if(m==WM_CHAR&&(a==27||a==9||a==13||a==6))return 0;
  if(m==WM_MOUSEWHEEL && h!=p->detail)return SendMessageW(p->w,m,a,l);
 }catch(...){PostMessageW(p->w,WM_CLOSE,0,0);return 0;}
 return DefSubclassProc(h,m,a,l);
}
static LRESULT CALLBACK proc(HWND h,UINT m,WPARAM a,LPARAM l){
 auto* p=reinterpret_cast<Panel*>(GetWindowLongPtrW(h,GWLP_USERDATA));
 try{
  if(m==WM_CREATE){
   p=new Panel;p->w=h;SetWindowLongPtrW(h,GWLP_USERDATA,reinterpret_cast<LONG_PTR>(p));
   p->scale=*static_cast<double*>(reinterpret_cast<CREATESTRUCTW*>(l)->lpCreateParams);
   p->font[0]=p->make(13,400);p->font[1]=p->make(15,600);p->font[2]=p->make(12,700);p->font[3]=p->make(36,700);p->font[4]=p->make(16,700);
   p->rich=LoadLibraryExW(L"Msftedit.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
   if(!p->rich||!p->load())return -1;
   p->search=CreateWindowExW(0,L"EDIT",L"",WS_CHILD|WS_VISIBLE|ES_AUTOHSCROLL,0,0,1,1,h,nullptr,GetModuleHandleW(nullptr),nullptr);
   p->detail=CreateWindowExW(0,MSFTEDIT_CLASS,L"",WS_CHILD|WS_VISIBLE|WS_VSCROLL|ES_MULTILINE|ES_READONLY|ES_AUTOVSCROLL|ES_NOHIDESEL,0,0,1,1,h,nullptr,GetModuleHandleW(nullptr),nullptr);
   if(!p->search||!p->detail)return -1;
   for(auto c:{p->search,p->detail}){
    if(!SetWindowSubclass(c,child,1,reinterpret_cast<DWORD_PTR>(p)))return -1;
    SendMessageW(c,WM_SETFONT,reinterpret_cast<WPARAM>(p->font[4]),FALSE);
   }
   SendMessageW(p->search,EM_SETLIMITTEXT,160,0);
   SendMessageW(p->search,EM_SETCUEBANNER,TRUE,reinterpret_cast<LPARAM>(L"Search by mission, planet, item or NPC"));
   SendMessageW(p->detail,EM_EXLIMITTEXT,0,1048576);
   SendMessageW(p->detail,EM_SETBKGNDCOLOR,0,card);
   p->layout();p->filter();return 0;
  }
  if(!p)return DefWindowProcW(h,m,a,l);
  switch(m){
   case WM_GETMINMAXINFO:{
    auto info=reinterpret_cast<MINMAXINFO*>(l);
    info->ptMinTrackSize={p->px(750),p->px(520)};return 0;
   }
   case WM_SIZE:if(a!=SIZE_MINIMIZED&&p->detail)p->layout();return 0;
   case WM_SETFOCUS:if(p->search)SetFocus(p->search);return 0;
   case WM_ERASEBKGND:return 1;
   case WM_PAINT:p->paint();return 0;
   case WM_CTLCOLOREDIT:SetTextColor(reinterpret_cast<HDC>(a),white);SetBkColor(reinterpret_cast<HDC>(a),card);return reinterpret_cast<LRESULT>(p->brush);
   case WM_COMMAND:
    if(HIWORD(a)==EN_CHANGE&&reinterpret_cast<HWND>(l)==p->search&&!p->quiet)SetTimer(h,1,120,nullptr);
    return 0;
   case WM_TIMER:
    KillTimer(h,a);
    if(a==1)p->input();
    if(a==2){p->copied=false;InvalidateRect(h,&p->copy,FALSE);}
    return 0;
   case WM_KEYDOWN:case WM_SYSKEYDOWN:if(key(p,a))return 0;break;
   case WM_MOUSEWHEEL:{
    POINT pt={GET_X_LPARAM(l),GET_Y_LPARAM(l)};ScreenToClient(h,&pt);
    if(pt.x>=p->mid)return SendMessageW(p->detail,m,a,l);
    int dir=GET_WHEEL_DELTA_WPARAM(a)>0?-1:1;
    p->view.first=std::clamp(p->view.first+dir*3,0,std::max(0,int(p->hits.size())-p->visible));
    InvalidateRect(h,&p->list,FALSE);return 0;
   }
   case WM_LBUTTONDOWN:{
    POINT pt={GET_X_LPARAM(l),GET_Y_LPARAM(l)};
    if(PtInRect(&p->back,pt))p->goBack();
    else if(PtInRect(&p->reset,pt)){p->remember();p->jump({});SetFocus(p->search);}
    else if(PtInRect(&p->box,pt))SetFocus(p->search);
    else if(PtInRect(&p->copy,pt))p->copyText();
    else if(PtInRect(&p->list,pt)){
     int i=(pt.y-p->list.top)/p->row;
     if(pt.x>=p->mid-p->px(8)){
      p->view.first=std::clamp(int((pt.y-p->list.top)*int(p->hits.size())/(p->height-p->list.top)),0,std::max(0,int(p->hits.size())-p->visible));
      InvalidateRect(h,&p->list,FALSE);
     }else if(i<p->visible && p->view.first+i<int(p->hits.size()))p->go(p->view.first+i);
    }else for(int j=0;j<tabCount;j++)if(PtInRect(&p->category[j],pt)){p->changeTab(j);break;}
    return 0;
   }
   case WM_CLOSE:DestroyWindow(h);return 0;
   case WM_NCDESTROY:SetWindowLongPtrW(h,GWLP_USERDATA,0);delete p;break;
  }
 }catch(...){
  if(m==WM_CREATE)return -1;
  PostMessageW(h,WM_CLOSE,0,0);return 0;
 }
 return DefWindowProcW(h,m,a,l);
}
static HWND window=nullptr;
}
bool openHoloPanel(void* owner){
 using namespace HoloPanel;
 auto parent=static_cast<HWND>(owner);
 if(!IsWindow(parent)||GetWindowThreadProcessId(parent,nullptr)!=GetCurrentThreadId())return false;
 if(IsWindow(window)&&GetWindow(window,GW_OWNER)==parent&&GetWindowLongPtrW(window,GWLP_WNDPROC)==reinterpret_cast<LONG_PTR>(&proc)){
  ShowWindow(window,SW_RESTORE);SetForegroundWindow(window);SetFocus(window);return true;
 }
 WNDCLASSW cls={};cls.lpfnWndProc=proc;cls.hInstance=GetModuleHandleW(nullptr);
 cls.hCursor=LoadCursorW(nullptr,IDC_ARROW);cls.lpszClassName=panelClass;
 if(!RegisterClassW(&cls)&&GetLastError()!=ERROR_CLASS_ALREADY_EXISTS)return false;
 MONITORINFO mi={sizeof(mi)};
 if(!GetMonitorInfoW(MonitorFromWindow(parent,MONITOR_DEFAULTTONEAREST),&mi))return false;
 RECT area=mi.rcWork,game={};GetWindowRect(parent,&game);
 int aw=area.right-area.left,ah=area.bottom-area.top;
 double scale=std::min({1.45,std::max(1.,double(aw)/1920.),aw/780.,ah/550.});
 int width=std::min(aw-8,std::max(int(770*scale),std::min(int(1100*scale),int(game.right-game.left)-32)));
 int height=std::min(ah-8,std::max(int(535*scale),std::min(int(774*scale),int(game.bottom-game.top)-24)));
 if(scale<.69||width<1||height<1)return false;
 int x=std::clamp((game.left+game.right-width)/2,area.left,area.right-width);
 int y=std::clamp((game.top+game.bottom-height)/2,area.top,area.bottom-height);
 window=CreateWindowExW(0,panelClass,L"Old Flurry   /   HoloNet",WS_POPUP|WS_CAPTION|WS_SYSMENU|WS_THICKFRAME|WS_MAXIMIZEBOX|WS_CLIPCHILDREN,
   x,y,width,height,parent,nullptr,cls.hInstance,&scale);
 if(!window)return false;
 ShowWindow(window,SW_SHOWNORMAL);UpdateWindow(window);SetFocus(window);return true;
}
