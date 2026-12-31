'文件体的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='files'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* The pane body is a block scroller with a definite height, so the tree takes
   that height outright: the header row stays put and the levels below are the
   one scroller. */
{前缀}.root{{ {样式({
    '显示':'flex','弹性':'1 1 auto','弹性方向':'column',
    '高度':'100%','最小高度':0,
    '颜色':变量('dsw-alias-label-primary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':1.5,
})} }}

/* One 38px row flush under the pane's strip: the root's path, then reload at
   its end. With the strip's 38px above, its rule lies where the conversation
   header's does (ui-conversation ConversationRoot `.header`, 76px with the
   same rule). */
{前缀}.header{{ {样式({
    '显示':'flex','弹性':'0 0 auto','间距':f'4{像素}',
    '交叉轴对齐':'center','盒模型':'border-box',
    '高度':f'38{像素}','内边距':f'0 6{像素} 0 16{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

/* The margin plus the header's gap keeps the path 16px clear of reload. */
{前缀}.path{{ {样式({'右外边距':f'12{像素}'})} }}

{前缀}.body{{ {样式({
    '弹性':'1 1 auto','最小高度':0,
    #ui_工作区 的列表滚动条离面板边 2px，这里用稳定 gutter 顶掉右内边距，
    #不管树是否溢出，行都保持同样的内缩
    '右外边距':f'2{像素}','内边距':f'8{像素} 0 8{像素} 8{像素}',
    '溢出':'auto','滚动条槽':'stable',
})} }}

/* The bar also stops 2px short of the body's ends, matching its 2px edge
   offset. WebKit-only: the Firefox path has no track to inset. */
{前缀}.body::-webkit-scrollbar-track{{ {样式({'外边距':f'2{像素}'})} }}

{前缀}.level{{ {样式({
    '外边距':0,'内边距':0,'列表样式':'none',
})} }}

/* Every nested level indents by one step; the root level sits under the header. */
{前缀}.level .level{{ {样式({'左内边距':f'18{像素}'})} }}

{前缀}.item{{ {样式({'外边距':0,'内边距':0})} }}

{前缀}.row{{ {样式({
    '显示':'flex','间距':f'6{像素}','交叉轴对齐':'center',
    '宽度':'100%','最小宽度':0,
    #行与行紧挨着，悬停底色铺满整行；树的行距靠这条内边距，不靠行间空隙
    '内边距':f'5{像素} 10{像素}',
    '颜色':'inherit','字体':'inherit','文本对齐':'left',
    '背景':'transparent','边框':0,
    '边框圆角':变量('dsw-radius-md'),'光标':'pointer',
})} }}

{前缀}.row:hover{{ {样式({'背景':变量('dsw-alias-interactive-bg-hover')})} }}

/* The folder glyph rides the tertiary ink, as the workspace tree's does (ui-workspace Rows `.slot`). */
{前缀}.icon{{ {样式({
    '弹性':'0 0 auto','颜色':变量('dsw-alias-label-tertiary'),
})} }}

/* The type's coloured sheet at the folder glyph's 16px; its colour is its own. */
{前缀}.fileIcon{{ {样式({'弹性':'0 0 auto'})} }}

{前缀}.name{{ {样式({
    '最小宽度':0,'溢出':'hidden','空白':'nowrap','文本溢出':'ellipsis',
})} }}

/* Neither a file nor a directory: shown so the directory is reported whole,
   greyed so nobody tries to open it. */
{前缀}.other{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'default',
})} }}

{前缀}.other:hover{{ {样式({'背景':'transparent'})} }}

{前缀}.note{{ {样式({
    '外边距':0,'内边距':f'3{像素} 10{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),'字号':f'12{像素}',
})} }}

{前缀}.status{{ {样式({
    '显示':'flex','弹性方向':'column','内边距':f'12{像素} 10{像素}',
})} }}

{前缀}.statusLine{{ {样式({
    '外边距':0,'颜色':变量('dsw-alias-label-secondary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)','行高':1.6,
})} }}

/* The same icon button as the Sidebar's strip controls above it: a 28px
   circle around a 15px glyph. */
{前缀}.tool{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':f'6{像素}',
    '颜色':变量('dsw-alias-label-secondary'),'行高':1,
    '背景':'transparent','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),'光标':'pointer',
})} }}

{前缀}.tool svg{{ {样式({
    '宽度':f'15{像素}','高度':f'15{像素}',
})} }}

{前缀}.tool:hover{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.tool[aria-pressed='true']{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

/* The folder sheet before the chip's text; the chip's title row centres it
   on the text's line and spaces it. */
{前缀}.titleIcon{{ {样式({'弹性':'none'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'文件体样式',
}]
