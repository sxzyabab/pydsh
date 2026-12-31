'时间线的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='dsh-timeline'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.dsh-timeline{{ {样式({
    '盒模型':'border-box','高度':'100%','溢出':'auto','内边距':'1em',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'var({变量("dsh-content-font-size")}, 13px)','行高':1.5,
    '溢出换行':'anywhere',
})} }}

{前缀} *{{ {样式({'盒模型':'border-box'})} }}

{前缀} button,{前缀} select,{前缀} input,{前缀} textarea{{ {样式({
    '字体':'inherit','颜色':'inherit',
})} }}

{前缀} button{{ {样式({'光标':'pointer'})} }}

{前缀} button:disabled{{ {样式({'光标':'default','不透明度':0.5})} }}

{前缀}.timeline-panel-header,{前缀}.timeline-heading,{前缀}.timeline-detail-header{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':'.6em',
})} }}

{前缀}.timeline-panel-header{{ {样式({'下内边距':'1em'})} }}

{前缀}.timeline-tabs{{ {样式({
    '显示':'flex','间距':'1.2em',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '下外边距':'1em',
})} }}

{前缀}.timeline-tabs>button{{ {样式({
    '边框':0,'背景':'none',
    '颜色':变量('dsw-alias-label-secondary'),'内边距':'.6em 0',
})} }}

{前缀}.timeline-tabs>button[aria-selected=true]{{ {样式({
    '颜色':变量('dsw-alias-link'),
})} }}

{前缀}.timeline-tab-count{{ {样式({
    '字号':'.75em','内边距':'.2em .4em','边框圆角':'.3em',
    '背景':变量('dsw-alias-bg-layer-1'),
})} }}

{前缀}.timeline-muted{{ {样式({
    '字号':'.85em','颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.timeline-error,{前缀}.timeline-notice{{ {样式({
    '内边距':'.6em .8em','边框圆角':变量('dsw-radius-md'),
    '边框':'1px solid color-mix(in srgb,currentColor 25%,transparent)',
})} }}

{前缀}.timeline-error{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.timeline-empty{{ {样式({
    '内边距':'1.4em 1em','文本对齐':'center',
    '边框':f'1.5{像素} dashed var(--dsw-alias-border-l1)',
    '边框圆角':变量('dsw-radius-md'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.timeline-overview,{前缀}.timeline-summary,{前缀}.timeline-annotation{{ {样式({
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':变量('dsw-radius-md'),
    '内边距':'.8em 1em','外边距':'.6em 0',
})} }}

{前缀}.timeline-progress{{ {样式({
    '高度':'.4em','弹性':1,'背景':变量('dsw-alias-bg-layer-1'),
    '边框圆角':'.5em','溢出':'hidden',
})} }}

{前缀}.timeline-progress>span{{ {样式({
    '显示':'block','高度':'100%',
    '背景':f'var({变量("timeline-status")},var({变量("dsw-alias-link")}))',
})} }}

{前缀}.timeline-tasks,{前缀}.timeline-tasks ul,{前缀}.timeline-annotation-list,{前缀}.timeline-card-tasks{{ {样式({
    '列表样式':'none','外边距':0,'内边距':0,
})} }}

{前缀}.timeline-tasks ul{{ {样式({
    '行起始外边距':'.8em','行起始内边距':'.8em',
    '行起始边框':f'1.5{像素} solid var(--dsw-alias-border-l1)',
})} }}

{前缀}.timeline-task,{前缀}.timeline-card-task,{前缀}.timeline-dock-bar{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':'.5em',
})} }}

{前缀}.timeline-task-title{{ {样式({
    '弹性':1,'最小宽度':0,'文本对齐':'start','边框':0,'背景':'none',
})} }}

{前缀}.timeline-percent,{前缀}.timeline-dock-percent{{ {样式({
    '数字变体':'tabular-nums',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.timeline-dock{{ {样式({'宽度':'100%'})} }}

{前缀}.timeline-dock-bar{{ {样式({
    '最小高度':'2.2em','内边距':'.2em .6em',
    '边框圆角':变量('dsw-radius-md'),
    '盒阴影':变量('dsw-elevation-panel'),
})} }}

{前缀}.timeline-dock-title{{ {样式({
    '字重':500,'溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.timeline-dock-action,{前缀}.timeline-icon-button{{ {样式({
    '边框':0,'背景':'none',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.timeline-task-card{{ {样式({
    '外边距':'.4em 0 .8em 1.2em',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-md'),'溢出':'hidden',
})} }}

{前缀}.timeline-card-heading,{前缀}.timeline-card-progress{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':'.6em','内边距':'.4em .8em',
})} }}

{前缀}.timeline-card-failure{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
    '外边距':'.4em 0 .8em 1.2em',
})} }}

{前缀}.timeline-annotation-editor{{ {样式({
    '显示':'grid','间距':'.4em','内边距':'.6em',
    '边框圆角':变量('dsw-radius-md'),
    '盒阴影':变量('dsw-elevation-panel'),
})} }}

{前缀}.timeline-annotation-editor textarea,{前缀}.timeline-task-prompt textarea,{前缀}.timeline-settings textarea{{ {样式({
    '宽度':'100%','最小高度':'4em',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-base'),'内边距':'.6em',
})} }}

{前缀}.timeline-primary{{ {样式({
    '背景':变量('dsw-alias-label-primary'),
    '颜色':变量('dsw-alias-bg-base'),'边框':0,
    '边框圆角':变量('dsw-radius-md'),'内边距':'.4em .8em',
})} }}

{前缀}.timeline-delete{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.timeline-transfer{{ {样式({'显示':'grid','间距':'.6em'})} }}

{前缀}.timeline-column-headers,{前缀}.timeline-columns{{ {样式({
    '显示':'grid','间距':0,
})} }}

{前缀}.timeline-canvas{{ {样式({'定位':'relative'})} }}

{前缀}.timeline-column{{ {样式({
    '定位':'relative','最小高度':'8em',
    '行起始边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
})} }}

{前缀}.timeline-block{{ {样式({
    '定位':'absolute','行向内嵌':'.2em','溢出':'hidden',
    '文本对齐':'start',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '行起始边框':f'3{像素} solid var(--dsw-alias-link)',
    '边框圆角':'.3em','背景':变量('dsw-alias-bg-base'),
    '内边距':'.2em .4em',
})} }}

{前缀}.timeline-now{{ {样式({
    '定位':'absolute','行起始内嵌':0,
    '颜色':变量('dsw-alias-link'),'字号':'.75em',
})} }}

{前缀}.timeline-settings{{ {样式({'下内边距':'1.4em'})} }}

{前缀}.timeline-setting,{前缀}.timeline-switch-control{{ {样式({
    '显示':'grid','间距':'.3em','外边距':'.6em 0',
})} }}

{前缀}.timeline-task-controls{{ {样式({'显示':'grid','间距':'.4em'})} }}

{前缀}.timeline-task-grid{{ {样式({
    '显示':'grid','网格列模板':'1fr 1fr','间距':'.4em',
})} }}

{前缀}.timeline-detail-page{{ {样式({
    '显示':'flex','弹性方向':'column','间距':'.6em',
})} }}

{前缀}.timeline-markdown pre{{ {样式({
    '空白':'pre-wrap','溢出':'auto','内边距':'.6em',
    '背景':变量('dsw-alias-bg-layer-1'),
    '边框圆角':变量('dsw-radius-md'),
})} }}

{前缀} [data-status=done]{{ {样式({
    变量('timeline-status'):变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.timeline-dock [data-status=done]{{ {样式({
    变量('timeline-status'):变量('dsw-alias-state-success-primary'),
})} }}

{前缀} [data-status=active]{{ {样式({
    变量('timeline-status'):f'var({变量("dsw-alias-state-business-primary")},var({变量("dsw-alias-link")}))',
})} }}

{前缀}.timeline-dock [data-status=active]{{ {样式({
    变量('timeline-status'):f'var({变量("dsw-alias-state-business-primary")},var({变量("dsw-alias-link")}))',
})} }}

{前缀} [data-status=blocked]{{ {样式({
    变量('timeline-status'):变量('dsw-alias-state-warn-primary'),
})} }}

{前缀}.timeline-dock [data-status=blocked]{{ {样式({
    变量('timeline-status'):变量('dsw-alias-state-warn-primary'),
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀} *,{前缀}.timeline-dock *,{前缀}.timeline-tool-update *{{ {样式({
        '动画':'none!important','过渡':'none!important',
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'时间线样式',
}]
