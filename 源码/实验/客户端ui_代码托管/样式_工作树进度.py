'工作树进度的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='forge-worktree-progress'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.dock{{ {样式({
    '盒模型':'border-box',
    '宽度':'calc(100% - var(--dsh-composer-side-clearance) - var(--dsh-composer-side-clearance) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset))',
    '外边距':'0 auto',
})} }}

{前缀}.card{{ {样式({
    '定位':'relative','隔离':'isolate','盒模型':'border-box',
    '显示':'flex','弹性方向':'column','间距':f'6{像素}',
    '宽度':'100%',
    '最大宽度':'calc(var(--dsh-composer-card-max-width) - 4 * var(--dsh-composer-dock-inset))',
    '外边距':'0 auto','内边距':f'10{像素} 8{像素} 6{像素} 12{像素}',
    '边框':0,
    变量('dsw-elevation-stroke-color'):变量('dsw-alias-border-l1'),
    '边框圆角':变量('dsw-radius-md'),
    '盒阴影':变量('dsw-elevation-panel'),
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'13{像素}','行高':f'20{像素}',
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
})} }}

{前缀}.card::before{{ {样式({
    '定位':'absolute','层叠顺序':-1,'内嵌':0,
    '边框圆角':'inherit','背景':变量('dsw-specific-menu'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
    '内容':"''",'指针事件':'none',
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '最小宽度':0,'右内边距':f'4{像素}',
})} }}

{前缀}.glyph{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.warning{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-state-warn-primary'),
})} }}

{前缀}.title{{ {样式({'弹性':'none','字重':500})} }}

{前缀}.branch,
{前缀}.code{{ {样式({
    '最小宽度':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体族':变量('ds-font-family-code'),'字号':f'12{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.steps{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '外边距':0,'内边距':f'0 0 0 22{像素}','列表样式':'none',
})} }}

{前缀}.step{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '最小高度':f'24{像素}','颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.step[data-state='running']{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.step[data-state='failed']{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.step svg{{ {样式({'弹性':'none'})} }}

{前缀}.done{{ {样式({'颜色':变量('dsw-alias-state-success-primary')})} }}

{前缀}.failed{{ {样式({'颜色':变量('dsw-alias-state-error-primary')})} }}

{前缀}.waiting{{ {样式({
    '弹性':'none','盒模型':'border-box','宽度':f'14{像素}',
    '高度':f'14{像素}',
    '边框':f'1.5{像素} solid var(--dsw-alias-label-dimmed)',
    '边框圆角':'50%','角形状':'round',
})} }}

{前缀}.details{{ {样式({
    '显示':'grid','网格列模板':'auto minmax(0, 1fr)',
    '间距':f'2{像素} 12{像素}','外边距':f'2{像素} 0 0 22{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.details dt{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.details dd{{ {样式({'外边距':0})} }}

{前缀}.message{{ {样式({
    '最大高度':f'120{像素}','垂直溢出':'auto',
    '溢出换行':'anywhere','空白':'pre-wrap',
})} }}

{前缀}.footer{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'8{像素}','最小高度':f'28{像素}',
})} }}

{前缀}.disclosure{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '高度':f'28{像素}','内边距':f'0 6{像素}','边框':0,
    '边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':'inherit','字号':f'12{像素}','光标':'pointer',
})} }}

{前缀}.disclosure:focus-visible{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

@media (hover: hover){{
    {前缀}.disclosure:hover{{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover'),
        '颜色':变量('dsw-alias-label-secondary'),
    })} }}
}}

{前缀}.chevron,
{前缀}.chevronOpen{{ {样式({
    '弹性':'none','过渡':'transform 120ms ease',
})} }}

{前缀}.chevronOpen{{ {样式({'变换':'rotate(90deg)'})} }}

{前缀}.actions{{ {样式({
    '显示':'inline-flex','弹性换行':'wrap','主轴对齐':'flex-end',
    '间距':f'4{像素}','左外边距':'auto',
})} }}

{前缀}.note,
{前缀}.error{{ {样式({
    '外边距':f'0 0 0 22{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.error{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),'溢出换行':'anywhere',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'工作树进度样式',
}]
