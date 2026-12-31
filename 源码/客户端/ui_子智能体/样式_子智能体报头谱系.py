'子智能体报头谱系的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='subagent-header-lineage'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '定位':'relative','显示':'inline-flex','交叉轴对齐':'center',
    '间距':f'10{像素}','最小宽度':0,
})} }}

{前缀}.switcherRoot{{ {样式({
    '最小宽度':0,'左外边距':f'6{像素}',
})} }}

{前缀}.trigger,{前缀}.switcherTrigger{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center',
    '最小高度':f'28{像素}','内边距':f'3{像素} 2{像素}',
    '边框':0,'边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}','光标':'pointer',
})} }}

{前缀}.trigger{{ {样式({'间距':f'4{像素}'})} }}

{前缀}.switcherTrigger{{ {样式({
    '间距':f'4{像素}','最小宽度':0,'最大宽度':f'244{像素}',
    '颜色':变量('dsw-alias-label-primary'),'字重':500,
})} }}

{前缀}.ancestorSwitcherTrigger{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'字重':400,
})} }}

{前缀}.switcherTitle{{ {样式({
    '弹性':1,'最小宽度':0,'溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.switcherTrigger svg{{ {样式({'弹性':'none'})} }}

{前缀}.activitySlot{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '主轴对齐':'center','宽度':f'14{像素}','高度':f'14{像素}',
})} }}

{前缀}.trigger:hover,{前缀}.trigger:focus-visible{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.switcherTrigger:hover,{前缀}.switcherTrigger:focus-visible{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.ancestorSwitcherTrigger:hover,{前缀}.ancestorSwitcherTrigger:focus-visible{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.trigger svg,{前缀}.switcherTrigger svg{{ {样式({
    '过渡':f'transform {120*毫秒} ease',
})} }}

{前缀}.triggerOpen{{ {样式({'变换':'rotate(180deg)'})} }}

{前缀}.menu{{ {样式({
    '定位':'fixed','层叠顺序':100,'盒模型':'border-box',
    '显示':'flex','弹性方向':'column',
    '宽度':f'336{像素}',
    '最大宽度':'min(400px, calc(100vw - 32px))',
    '最大高度':'min(560px, calc(100vh - 140px))',
    '内边距':f'4{像素}','溢出':'hidden',
    '边框圆角':变量('dsw-radius-lg'),
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l1)',
    '盒阴影':变量('dsw-elevation-prominent'),
})} }}

/* 菜单皮肤放伪元素：菜单自身加 backdrop-filter 会变成 fixed 后代的包含块，侧栏按钮提示会被夹进菜单并被 overflow 裁掉 */
{前缀}.menu::before{{ {样式({
    '内容':"''",'定位':'absolute','层叠顺序':-1,'内嵌':0,
    '边框圆角':'inherit','背景':变量('dsw-specific-menu'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
})} }}

{前缀}.menuBody{{ {样式({
    '显示':'flex','弹性方向':'column','弹性':'1 1 auto',
    '最小高度':0,'溢出':'auto',
})} }}

{前缀}.node{{ {样式({
    '定位':'relative','最小宽度':0,
})} }}

{前缀}.menuBody > .node{{ {样式({
    '左外边距':f'-2{像素}',
})} }}

{前缀}.row{{ {样式({
    '定位':'relative','显示':'flex','交叉轴对齐':'flex-start',
    '间距':f'6{像素}','盒模型':'border-box','宽度':'100%',
    '最小高度':f'44{像素}','内边距':f'6{像素} 7{像素} 6{像素} 9{像素}',
    '边框':0,'边框圆角':变量('dsw-radius-md'),
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '字号':f'12{像素}','行高':f'17{像素}',
    '文本对齐':'left','光标':'pointer','轮廓':'none',
})} }}

{前缀}.row:hover > .clickarea,{前缀}.row:focus-visible > .clickarea{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.clickarea{{ {样式({
    '盒模型':'border-box','显示':'flex','弹性':1,
    '自身交叉轴对齐':'stretch','交叉轴对齐':'flex-start',
    '间距':f'6{像素}','最小宽度':0,
    '外边距':f'-6{像素} -7{像素} -6{像素}',
    '内边距':f'6{像素} 7{像素}',
    '边框圆角':变量('dsw-radius-md'),
})} }}

{前缀}.rowActivitySlot{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '主轴对齐':'center','宽度':f'14{像素}','高度':f'17{像素}',
})} }}

{前缀}.disclosure,{前缀}.disclosureSpace{{ {样式({
    '弹性':'none','宽度':f'14{像素}','高度':f'17{像素}',
})} }}

{前缀}.disclosure{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '内边距':0,'边框':0,'背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer','过渡':f'transform {120*毫秒} ease',
})} }}

{前缀}.disclosure svg{{ {样式({
    '宽度':f'12{像素}','高度':f'12{像素}',
})} }}

{前缀}.disclosure:hover{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.disclosureOpen{{ {样式({'变换':'rotate(90deg)'})} }}

{前缀}.content{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column','最小宽度':0,
})} }}

{前缀}.label,{前缀}.summary{{ {样式({
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.label{{ {样式({
    '颜色':'inherit','字重':400,
})} }}

{前缀}.currentLabel{{ {样式({'字重':600})} }}

{前缀}.summary,{前缀}.metrics{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'10{像素}','行高':f'15{像素}',
})} }}

{前缀}.metrics{{ {样式({
    '显示':'grid','网格行模板':f'17{像素} 15{像素}',
    '弹性':'none','数字变体':'tabular-nums',
    '文本对齐':'right','空白':'nowrap',
})} }}

{前缀}.metricToken{{ {样式({
    '网格行':1,'行高':f'17{像素}',
})} }}

{前缀}.metricDuration{{ {样式({'网格行':2})} }}

{前缀}.sidebarButton{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '主轴对齐':'center','宽度':f'28{像素}','高度':f'28{像素}',
    '外边距':f'4{像素} 0','内边距':f'6{像素}',
    '边框':0,'边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer',
})} }}

{前缀}.sidebarButton:hover,{前缀}.sidebarButton:focus-visible{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.children{{ {样式({
    '定位':'relative','左外边距':f'16{像素}','左内边距':f'3{像素}',
})} }}

{前缀}.children::before,{前缀}.children > .node::before{{ {样式({
    '内容':"''",'定位':'absolute','左':0,
    '左边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.children::before{{ {样式({
    '上':f'-23{像素}','高度':f'23{像素}',
})} }}

{前缀}.children[aria-busy='true']::before{{ {样式({
    '内容':'none',
})} }}

{前缀}.children > .node::before{{ {样式({
    '上':0,'下':0,'左':f'-3{像素}',
})} }}

{前缀}.children > .node:last-child::before{{ {样式({
    '下':'auto','高度':f'15{像素}',
})} }}

{前缀}.children > .node > .row::before{{ {样式({
    '内容':"''",'定位':'absolute','上':f'14{像素}',
    '左':f'-3{像素}','宽度':f'12{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.notice,{前缀}.error{{ {样式({
    '内边距':f'8{像素} 10{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','行高':f'16{像素}',
})} }}

{前缀}.error{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'10{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.refresh{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '间距':f'3{像素}','内边距':f'3{像素} 5{像素}',
    '边框':0,'边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':'inherit','光标':'pointer',
})} }}

{前缀}.refresh svg{{ {样式({
    '宽度':f'12{像素}','高度':f'12{像素}',
})} }}

{前缀}.refresh:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'子智能体报头谱系样式',
}]
