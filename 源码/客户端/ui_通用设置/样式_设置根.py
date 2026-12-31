'设置根的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='settingsRoot'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.triggerRow{{ {样式({
    '定位':'relative','弹性':'none','显示':'flex','交叉轴对齐':'center',
    '间距':f'8{像素}','宽度':'calc(100% + 4px)','外边距':f'4{像素} -2{像素}',
})} }}

{前缀}.triggerRow.railRow{{ {样式({
    '宽度':f'36{像素}','外边距':f'8{像素} 0 10{像素}',
})} }}

{前缀}.trigger{{ {样式({
    '弹性':1,'最小宽度':'0','显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '宽度':'auto','高度':f'42{像素}','外边距':0,'内边距':f'0 10{像素} 0 8{像素}',
    '盒模型':'border-box','边框':'none','边框圆角':变量('dsw-radius-md'),
    '背景':'transparent','光标':'pointer','溢出':'hidden',
    '颜色':变量('dsw-alias-label-primary'),
    '字体族':'inherit','字号':f'14{像素}','行高':f'22{像素}',
})} }}

{前缀}.trigger:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

/* Rail trigger: the same 36x36 box and 12px rounding as the other rail controls. */
{前缀}.trigger.rail{{ {样式({
    '弹性':'none','宽度':f'36{像素}','高度':f'36{像素}','外边距':0,
    '主轴对齐':'center','间距':0,'内边距':0,
})} }}

{前缀}.triggerLabel{{ {样式({
    '溢出':'hidden','空白':'nowrap',
})} }}

/* Full-viewport layer (figma Mask 501:29946 #000@24%): mask tokens match the Modal primitive. */
{前缀}.overlay{{ {样式({
    '定位':'fixed','内嵌':0,'层叠顺序':1000,
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
})} }}

/* The full-viewport overlay blocks background clicks above the painted mask too. */
{前缀}.mask{{ {样式({
    '定位':'absolute',
    '内嵌':'var(--dsh-frame-chrome-top, 0px) 0 0',
    '背景':变量('dsw-alias-bg-mask-1'),
    '背景滤镜':变量('dsw-mask-blur'),
})} }}

/* Settings uses a shared 800×800 panel; longer sections scroll inside the options column. */
{前缀}.panel{{ {样式({
    '定位':'relative','层叠顺序':1,'显示':'flex',
    '宽度':f'800{像素}',
    '高度':'min(800px, calc(100vh - 2 * max(24px, var(--dsh-frame-overlay-top, 24px))))',
    '最大宽度':'calc(100vw - 48px)',
    '边框圆角':变量('dsw-radius-panel'),'溢出':'hidden',
    '背景':变量('dsw-alias-bg-layer-2'),
    '盒阴影':变量('dsw-elevation-prominent'),
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
})} }}

{前缀}.panel:focus{{ {样式({'轮廓':'none'})} }}

/* Nav rail (figma .Setting-nav 501:29958): 188 wide, pad (12,22,12,0), gap 18. */
{前缀}.nav{{ {样式({
    '弹性':'none','显示':'flex','弹性方向':'column','间距':f'18{像素}',
    '宽度':f'188{像素}','内边距':f'22{像素} 12{像素} 0','盒模型':'border-box',
})} }}

/* Title row (figma 501:29959): 16/500 lh24, 12px side padding. */
{前缀}.navTitle{{ {样式({
    '内边距':f'0 12{像素}','字号':f'16{像素}','行高':f'24{像素}','字重':500,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

/* Cell stack (figma 501:29961): gap 4. */
{前缀}.navList{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'4{像素}','垂直溢出':'auto',
})} }}

/* Nav cell (figma .Setting-nav-cell 501:29962): 164x40, r12. */
{前缀}.navCell{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '高度':f'40{像素}','内边距':f'9{像素} 16{像素} 9{像素} 12{像素}',
    '盒模型':'border-box','边框':'none','边框圆角':变量('dsw-radius-md'),
    '背景':'transparent','光标':'pointer','字体族':'inherit',
    '字号':f'14{像素}','行高':f'22{像素}','字重':400,
    '颜色':变量('dsw-alias-label-primary'),'文本对齐':'left',
})} }}

{前缀}.navCell:hover{{ {样式({
    '背景':变量('dsw-specific-sidebar-nav-item-hover'),
})} }}

{前缀}.navCell.active{{ {样式({
    '背景':变量('dsw-specific-sidebar-nav-item-active'),
})} }}

{前缀}.navIcon{{ {样式({'弹性':'none'})} }}

{前缀}.navLabel{{ {样式({
    '弹性':1,'最小宽度':'0','溢出':'hidden','空白':'nowrap','文本溢出':'ellipsis',
})} }}

/* Content column (figma Content 501:29980): header + options. */
{前缀}.content{{ {样式({
    '弹性':1,'最小宽度':'0','显示':'flex','弹性方向':'column',
})} }}

/* Header (figma .Header 501:29981): h54, pad (10,20,14,8), close right. */
{前缀}.header{{ {样式({
    '弹性':'none','显示':'flex','交叉轴对齐':'flex-start','主轴对齐':'space-between',
    '间距':f'8{像素}','高度':f'54{像素}','内边距':f'20{像素} 14{像素} 8{像素} 10{像素}',
    '盒模型':'border-box',
})} }}

{前缀}.actions{{ {样式({
    '最小宽度':'0','显示':'flex','交叉轴对齐':'center','主轴对齐':'flex-end',
    '间距':f'8{像素}','左外边距':'auto',
})} }}

/* Compact close control. */
{前缀}.close{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':0,'边框':'none',
    '边框圆角':变量('dsw-radius-sm'),'背景':'transparent','光标':'pointer',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.close:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

/* Options area (figma Options 501:29983): pad (24,0,24,24), scrolls. */
{前缀}.options{{ {样式({
    '弹性':1,'最小高度':'0','内边距':f'0 24{像素} 24{像素}','垂直溢出':'auto',
})} }}

/* Visually-hidden text seat (close button accessible name from slot content). */
{前缀}.hiddenLabel{{ {样式({
    '定位':'absolute','宽度':f'1{像素}','高度':f'1{像素}',
    '溢出':'hidden','裁剪':'rect(0 0 0 0)','空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'设置根样式',
}]
