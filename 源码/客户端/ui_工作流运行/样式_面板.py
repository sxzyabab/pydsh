'工作流运行面板的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='WorkflowRunPanel'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '宽度':'100%','最小宽度':0,
})} }}

{前缀}.runHeader{{ {样式({
    '盒模型':'border-box','显示':'flex','交叉轴对齐':'center',
    '间距':f'6{像素}','宽度':'100%','最小宽度':0,'高度':f'32{像素}',
    '内边距':f'0 8{像素}','边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-module-platform'),
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.runHeader:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

/* 悬停从三级色提到二级色。旧写法在 Python 里改 style.color，两次往返，挪到这里一次都不用 */
{前缀}.runHeader:hover{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.runLeading{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '宽度':f'calc(16{像素} + var(--dsh-content-font-delta, 0{像素}))',
    '高度':f'calc(16{像素} + var(--dsh-content-font-delta, 0{像素}))',
    '交叉轴对齐':'center','主轴对齐':'center','右外边距':0,'颜色':'inherit',
})} }}

{前缀}.runTitle{{ {样式({
    '溢出':'hidden','弹性':'none','最大宽度':'42%','颜色':'inherit',
    '字号':f'var(--dsh-content-font-size-secondary, 13{像素})',
    '字重':510,
    '行高':f'calc(24{像素} + var(--dsh-content-font-delta, 0{像素}))',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.runSummary{{ {样式({
    '溢出':'hidden','弹性':1,'最小宽度':0,'颜色':'inherit',
    '字号':f'var(--dsh-content-font-size-secondary, 13{像素})',
    '行高':f'calc(18{像素} + var(--dsh-content-font-delta-secondary, 0{像素}))',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.statusTail{{ {样式({
    '显示':'inline-flex','弹性':'none','高度':f'20{像素}',
    '交叉轴对齐':'center','间距':f'4{像素}','溢出':'hidden',
    '字号':f'11{像素}','字重':510,'行高':f'16{像素}',
    '颜色':'inherit','空白':'nowrap',
})} }}

{前缀}.phaseHeader{{ {样式({
    '盒模型':'border-box','显示':'flex','交叉轴对齐':'center',
    '间距':f'6{像素}','宽度':'100%','最小宽度':0,'高度':f'32{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.phaseHeader:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}','边框圆角':变量('dsw-radius-md'),
})} }}

/* 与 runHeader 一致：悬停提亮到二级色 */
{前缀}.phaseHeader:hover{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.phaseLeading{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '宽度':f'calc(16{像素} + var(--dsh-content-font-delta, 0{像素}))',
    '高度':f'calc(16{像素} + var(--dsh-content-font-delta, 0{像素}))',
    '交叉轴对齐':'center','主轴对齐':'center','右外边距':0,'颜色':'inherit',
})} }}

{前缀}.phaseTitle{{ {样式({
    '溢出':'hidden','弹性':'0 1 auto','最小宽度':0,'最大宽度':'42%',
    '颜色':'inherit',
    '字号':f'var(--dsh-content-font-size-secondary, 13{像素})',
    '行高':f'calc(24{像素} + var(--dsh-content-font-delta, 0{像素}))',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.phaseCount{{ {样式({
    '溢出':'hidden','弹性':1,'最小宽度':0,'颜色':'inherit',
    '字号':f'var(--dsh-content-font-size-secondary, 13{像素})',
    '行高':f'calc(20{像素} + var(--dsh-content-font-delta-secondary, 0{像素}))',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

/* Column width scales with the text (~132/13 ≈ 10px per font-size px) so
   larger sizes keep the same status text visible instead of truncating. */
{前缀}.phaseStatus{{ {样式({
    '溢出':'hidden','弹性':'none',
    '宽度':f'calc(132{像素} + var(--dsh-content-font-delta-secondary, 0{像素}) * 10)',
    '颜色':'inherit',
    '字号':f'var(--dsh-content-font-size-secondary, 13{像素})',
    '行高':f'calc(20{像素} + var(--dsh-content-font-delta-secondary, 0{像素}))',
    '文本对齐':'right','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.separator{{ {样式({
    '弹性':'none','宽度':f'2{像素}','高度':f'2{像素}',
    '边框圆角':'50%','角形状':'round',
    '背景':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.phaseList{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'4{像素}',
    '最小宽度':0,'内边距':f'4{像素} 0 0 16{像素}',
})} }}

{前缀}.phase{{ {样式({'最小宽度':0})} }}

{前缀}.members{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '最小宽度':0,'内边距':f'0 0 0 16{像素}',
})} }}

{前缀}.memberRow,{前缀}.memberButton{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'12{像素}',
    '宽度':'100%','最小宽度':0,
    '最小高度':f'calc(24{像素} + var(--dsh-content-font-delta, 0{像素}))',
    '内边距':0,'边框':0,'边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-secondary'),
    '字体':'inherit','文本对齐':'left',
})} }}

{前缀}.memberButton{{ {样式({'光标':'pointer'})} }}

{前缀}.memberButton .memberLabel{{ {样式({
    '颜色':变量('dsw-alias-link'),'字重':'500','文本装饰':'none',
})} }}

{前缀}.memberButton:hover .memberLabel,{前缀}.memberButton:focus-visible .memberLabel{{ {样式({
    '文本装饰':'underline dotted','下划线偏移':f'3{像素}',
})} }}

{前缀}.dotSlot{{ {样式({
    '显示':'inline-flex','弹性':'none','宽度':f'16{像素}',
    '高度':f'calc(24{像素} + var(--dsh-content-font-delta, 0{像素}))',
    '交叉轴对齐':'center','主轴对齐':'center','溢出':'hidden',
})} }}

{前缀}.memberButton:focus-visible{{ {样式({'轮廓':'none'})} }}

{前缀}.memberButton:focus-visible .memberLabelWrap{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-1{像素}',
})} }}

{前缀}.memberLabelWrap{{ {样式({
    '显示':'flex','溢出':'hidden','弹性':1,'最小宽度':0,
    '高度':f'calc(24{像素} + var(--dsh-content-font-delta, 0{像素}))',
    '交叉轴对齐':'center','内边距':f'0 2{像素}',
    '边框圆角':变量('dsw-radius-sm'),
})} }}

/* Body size, not the secondary tier: the member label is the panel's
   content (an agent's task), while the run/phase headers, counts, and
   statuses around it are chrome one step down. */
{前缀}.memberLabel{{ {样式({
    '溢出':'hidden','弹性':1,'最小宽度':0,
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'var(--dsh-content-font-size, 14{像素})',
    '行高':f'calc(24{像素} + var(--dsh-content-font-delta, 0{像素}))',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.memberStatus{{ {样式({
    '弹性':'none','溢出':'hidden','宽度':f'64{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'var(--dsh-content-font-size-secondary, 13{像素})',
    '行高':f'calc(20{像素} + var(--dsh-content-font-delta-secondary, 0{像素}))',
    '文本对齐':'right','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.empty{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'var(--dsh-content-font-size-secondary, 13{像素})',
    '行高':f'calc(20{像素} + var(--dsh-content-font-delta-secondary, 0{像素}))',
    '内边距':0,
})} }}

@media (max-width: 560px){{
    {前缀}.phaseList,{前缀}.members{{ {样式({
        '左内边距':f'12{像素}',
    })} }}
}}

{前缀}.headerContent{{ {样式({'弹性':1})} }}

{前缀}.headerContentLayout{{ {样式({'间距':f'6{像素}'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-workflow-run',
}]
