'文本预览的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='text-preview'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* The preview takes the pane's definite height outright, so the header stays
   put while the body below owns the remaining height. A renderer may replace
   the body's scrolling role with an inner scrollport. */
{前缀}.preview{{ {样式({
    '显示':'flex','弹性':'1 1 auto','弹性方向':'column',
    '高度':'100%','最小高度':0,
})} }}

/* One 38px row flush under the pane's strip: the path, then the type's
   controls at its end. With the strip's 38px above, its rule lies where the
   conversation header's does (ui-conversation ConversationRoot `.header`,
   76px with the same rule), so the two lines meet at the column edge.

   The same row, path, and controls are drawn by the files tab
   (ui-sidebar-files FilesBody `.header`); TODO: once the artifact and slot
   surfaces settle, one copy in ui-primitives could serve every pane header. */
{前缀}.header{{ {样式({
    '显示':'flex','弹性':'0 0 auto','间距':f'4{像素}',
    '交叉轴对齐':'center','盒模型':'border-box',
    '高度':f'38{像素}','内边距':f'0 6{像素} 0 16{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.path{{ {样式({'右外边距':f'12{像素}'})} }}

/* Announced, not applied: the reader keeps the text they are looking at. */
{前缀}.changed{{ {样式({
    '显示':'flex','弹性':'0 0 auto','间距':f'10{像素}',
    '交叉轴对齐':'center','外边距':0,'内边距':f'6{像素} 10{像素}',
    '颜色':变量('dsw-alias-label-secondary'),'字号':f'12{像素}',
    '背景':变量('dsw-alias-bg-layer-2'),
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
})} }}

{前缀}.body{{ {样式({
    '定位':'relative','弹性':'1 1 auto','最小高度':0,
    '外边距':0,'内边距':0,'溢出':'auto',
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
    '颜色':变量('dsw-alias-label-primary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '字体族':'var(--dsw-font-mono, ui-monospace, monospace)',
    '行高':1.6,'空白':'pre',
})} }}

{前缀}.body::-webkit-scrollbar-track{{ {样式({'外边距':f'2{像素}'})} }}

{前缀}.body:has([data-code-preview]){{ {样式({
    '显示':'flex','弹性方向':'column','溢出':'hidden',
})} }}

{前缀}.body:has([data-pdf-preview]){{ {样式({
    '背景':变量('dsw-alias-bg-document-preview'),
})} }}

{前缀}.wrap{{ {样式({
    '空白':'pre-wrap','断词':'break-word',
})} }}

{前缀}.textDocument{{ {样式({
    '盒模型':'border-box','最小宽度':'100%','最小高度':'100%',
    '内边距':f'8{像素}',
})} }}

{前缀}.page{{ {样式({
    '外边距':0,'字体':变量('dsw-font-markdown-code-block'),'空白':'inherit',
})} }}

{前缀}.line{{ {样式({'内边距':f'0 10{像素}'})} }}

{前缀}.lineTarget{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.empty{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'16{像素}',
    '交叉轴对齐':'center','主轴对齐':'center','盒模型':'border-box',
    '高度':'100%','内边距':f'0 24{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '字体族':变量('dsw-font-family'),'行高':1.6,
    '文本对齐':'center','空白':'normal',
})} }}

{前缀}.empty::after{{ {样式({
    '内容':"''",'弹性':'0 1 12%',
})} }}

{前缀}.emptyIcon{{ {样式({
    '弹性':'none','不透明度':0.6,'滤镜':'grayscale(1)',
})} }}

{前缀}.emptyLine{{ {样式({'外边距':0})} }}

{前缀}.retry{{ {样式({
    '显示':'inline-flex','弹性':'none','间距':f'6{像素}',
    '交叉轴对齐':'center','高度':f'32{像素}',
    '内边距':f'0 14{像素} 0 12{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '字体族':'inherit','背景':'transparent',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-md'),'光标':'pointer',
})} }}

{前缀}.retry:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.titleIcon{{ {样式({'弹性':'none'})} }}

{前缀}.statusLine{{ {样式({
    '显示':'flex','间距':f'10{像素}','交叉轴对齐':'center',
    '外边距':0,'内边距':f'6{像素} 10{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':1.6,'空白':'normal',
})} }}

{前缀}.status{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '交叉轴对齐':'center','主轴对齐':'center','盒模型':'border-box',
    '高度':'100%','内边距':f'12{像素} 10{像素}',
})} }}

{前缀}.action{{ {样式({
    '内边距':f'4{像素} 10{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '字体族':'var(--dsw-font, inherit)','空白':'normal',
    '背景':变量('dsw-alias-bg-layer-2'),
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-sm'),'光标':'pointer',
})} }}

{前缀}.action:hover{{ {样式({
    '背景':变量('dsw-alias-bg-layer-3'),
})} }}

{前缀}.more{{ {样式({
    '显示':'block','外边距':f'8{像素} 10{像素}','内边距':f'4{像素} 10{像素}',
    '颜色':变量('dsw-alias-label-secondary'),'字号':f'12{像素}',
    '字体族':'var(--dsw-font, inherit)','空白':'normal',
    '背景':变量('dsw-alias-bg-layer-2'),
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-sm'),'光标':'pointer',
})} }}

{前缀}.more:hover:not(:disabled){{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-bg-layer-3'),
})} }}

{前缀}.more:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'default',
})} }}

{前缀}.tool{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '交叉轴对齐':'center','主轴对齐':'center',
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

{前缀}.tool[data-textpreview-tool='auto-refresh'][aria-pressed='true']{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.viewerTool{{ {样式({
    '弹性':'none','宽度':'auto','最大宽度':f'160{像素}',
    '内边距':f'0 6{像素}','溢出':'hidden',
    '颜色':变量('dsw-alias-label-secondary'),'字号':f'12{像素}',
    '空白':'nowrap','文本溢出':'ellipsis',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'文本预览样式',
}]
