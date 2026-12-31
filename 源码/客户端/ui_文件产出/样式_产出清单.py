'产出清单的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='Deliverables'
前缀=f'[data-dsh-css="{样式模块}"]'

#动画名带模块前缀：@keyframes 是全局作用域，同名会互相覆盖
样式文本=f'''
{前缀}.root{{ {样式({
    变量('deliverable-fill'):'var(--dsw-static-neutral-50)',
    变量('deliverable-hover'):'var(--dsw-static-neutral-100)',
    '容器类型':'inline-size',
    '显示':'flex','弹性方向':'column','间距':f'16{像素}',
    '最小宽度':'0','上外边距':f'4{像素}',
})} }}

/* 相邻文件段之间只靠回合尾间距分开；交付是第一段时才保留默认上外边距 */
{前缀}.root[data-after-changes='true']{{ {样式({'上外边距':'0'})} }}

/* 没有任何交付物时整段不占位置 */
{前缀}.root[data-empty='true']{{ {样式({'显示':'none'})} }}

:global(body[data-ds-dark-theme]) {前缀}.root{{ {样式({
    变量('deliverable-fill'):'var(--dsw-static-neutral-850)',
    变量('deliverable-hover'):'var(--dsw-static-neutral-800)',
})} }}

{前缀}.hostStatus{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.hostStatus button{{ {样式({
    '内边距':f'2{像素} 10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '颜色':变量('dsw-alias-link'),'光标':'pointer',
    '字体':'inherit','字号':f'12{像素}','行高':f'18{像素}',
    '弹性':'none',
})} }}

{前缀}.hostStatus button:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.presented{{ {样式({
    '显示':'grid','网格列模板':'repeat(2, minmax(0, 1fr))',
    '间距':f'10{像素}','最小宽度':'0',
})} }}

{前缀}.presented[data-single='true']{{ {样式({
    '网格列模板':'minmax(0, 1fr)',
})} }}

{前缀}.file{{ {样式({
    '定位':'relative','盒模型':'border-box',
    '显示':'flex','交叉轴对齐':'center','间距':f'10{像素}',
    '最小宽度':'0','高度':f'60{像素}',
    '内边距':f'8{像素} 10{像素}','溢出':'hidden',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':'var(--deliverable-fill)',
    '颜色':变量('dsw-alias-label-primary'),
    '过渡':f'background-color {120*毫秒} ease',
})} }}

{前缀}.file:hover{{ {样式({'背景':'var(--deliverable-hover)'})} }}

{前缀}.cardPreview{{ {样式({
    '定位':'absolute','层叠顺序':1,'内嵌':0,'宽度':'100%',
    '内边距':'0','边框':'0','边框圆角':'inherit',
    '背景':'transparent','光标':'pointer',
})} }}

{前缀}.cardPreview:focus-visible{{ {样式({
    '轮廓':'none',
    '盒阴影':'inset 0 0 0 2px var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
})} }}

{前缀}.fileIcon{{ {样式({
    '定位':'relative','层叠顺序':2,'盒模型':'border-box',
    '弹性':'0 0 auto','显示':'grid','项目简写对齐':'center',
    '宽度':f'40{像素}','高度':f'40{像素}','溢出':'hidden',
    '指针事件':'none',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':f'10{像素}',
    '背景':'color-mix(in srgb, var(--dsw-static-neutral-00) 50%, transparent)',
    '颜色':变量('dsw-alias-link'),
})} }}

:global(body[data-ds-dark-theme]) {前缀}.fileIcon{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-static-neutral-00) 5%, transparent)',
})} }}

{前缀}.fileBody{{ {样式({
    '定位':'relative','层叠顺序':2,
    '显示':'flex','弹性':'1','交叉轴对齐':'center',
    '主轴对齐':'space-between','间距':f'12{像素}',
    '最小宽度':'0','指针事件':'none',
})} }}

{前缀}.details{{ {样式({
    '显示':'flex','弹性':'1','弹性方向':'column',
    '主轴对齐':'center','间距':f'2{像素}','最小宽度':'0',
})} }}

{前缀}.fileName{{ {样式({
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'13{像素}','字重':'500','行高':f'20{像素}',
})} }}

{前缀}.description{{ {样式({
    '溢出':'hidden','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'10{像素}','字重':'400','行高':f'16{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.description[data-error='true']{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.previewHint{{ {样式({'显示':'none'})} }}

{前缀}.file:hover .description:not([role='status']) .secondaryText{{ {样式({
    '显示':'none',
})} }}

{前缀}.file:hover .description:not([role='status']) .previewHint{{ {样式({
    '显示':'inline',
})} }}

{前缀}.toggle{{ {样式({
    '自身交叉轴对齐':'center','显示':'inline-flex',
    '交叉轴对齐':'center','间距':f'4{像素}','最小宽度':'0',
    '内边距':f'1{像素} 11{像素}','边框':'0',
    '边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'pointer',
    '字体':'inherit','字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.toggle:hover{{ {样式({'背景':变量('dsw-alias-interactive-bg-hover')})} }}

{前缀}.toggle svg{{ {样式({'弹性':'none','宽度':f'14{像素}','高度':f'14{像素}'})} }}

@container (max-width: 620px){{
    {前缀}.presented{{ {样式({'网格列模板':'minmax(0, 1fr)'})} }}
}}

{前缀}.actions{{ {样式({
    '显示':'inline-flex','弹性':'none','指针事件':'auto',
})} }}

{前缀}.secondaryText[data-success]{{ {样式({
    '动画名称':'Deliverables-success-fade',
    '动画时间函数':'ease-out','动画填充模式':'forwards',
})} }}

@keyframes Deliverables-success-fade{{
    to{{ {样式({'不透明度':0})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.secondaryText[data-success]{{ {样式({'动画名称':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-deliverables',
}]
