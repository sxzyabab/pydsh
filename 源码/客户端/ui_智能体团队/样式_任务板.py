'共享任务分区的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,像素,毫秒
lazy from .槽位 import 分区标识

__all__=['样式模块','所有样式']

样式模块='agent-team-tasks'
前缀=f'[data-dsh-css="{样式模块}"]'

#整块分区在投影没开启、没有任务时收起：收起标记出现即把这一节藏掉，
#与面板收起空分区是同一种做法，标题行不单独留在面板里
样式文本=f'''
[data-session-panel-section="{分区标识}"]:has({前缀}.收束标记){{ {样式({
    '显示':'none',
})} }}

{前缀}.root{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}','最小宽度':0,
})} }}

{前缀}.failure{{ {样式({
    '颜色':'var(--dsw-alias-state-error-primary)',
    '字号':f'12{像素}','行高':f'18{像素}',
    '溢出换行':'anywhere',
})} }}

{前缀}.item{{ {样式({'显示':'flex','弹性方向':'column','最小宽度':0})} }}

/* 行高与图标槽沿用面板一条行的高度，标题按主色，状态点在左 */
{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '宽度':'100%','高度':f'28{像素}','内边距':f'0 6{像素} 0 0',
    '边框':'none','边框圆角':'var(--dsw-radius-sm)',
    '背景':'transparent','文本对齐':'left',
    '颜色':'var(--dsw-alias-label-primary)',
    '字体':'inherit','字号':f'13{像素}','行高':f'20{像素}',
    '光标':'pointer',
    '过渡':f'background-color 120{毫秒} ease',
})} }}

@media (hover: hover){{
    {前缀}.row:hover{{ {样式({
        '背景':'var(--dsw-alias-interactive-bg-hover)',
    })} }}
}}

{前缀}.row:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.glyph{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '宽度':f'14{像素}','高度':f'14{像素}',
    '主轴对齐':'center',
})} }}

{前缀}.subject{{ {样式({
    '弹性':'1 1 auto','最小宽度':0,'溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.chevron{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '颜色':'var(--dsw-alias-label-tertiary)',
})} }}

/* 详情从标题的字边起，与任务行同一条左线 */
{前缀}.details{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'4{像素}',
    '内边距':f'2{像素} 6{像素} 8{像素} 30{像素}',
    '颜色':'var(--dsw-alias-label-secondary)',
    '字号':f'12{像素}','行高':f'18{像素}',
    '溢出换行':'anywhere',
})} }}

{前缀}.description{{ {样式({
    '外边距':0,'空白':'pre-wrap',
})} }}

{前缀}.blocked{{ {样式({
    '外边距':0,'颜色':'var(--dsw-alias-label-tertiary)',
})} }}

{前缀}.owner{{ {样式({
    '显示':'flex','间距':f'4{像素}','最小宽度':0,
    '外边距':0,'空白':'nowrap',
})} }}

{前缀}.ownerLabel{{ {样式({'弹性':'none'})} }}

{前缀}.ownerValue{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis',
})} }}'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'智能体团队任务板样式',
}]
