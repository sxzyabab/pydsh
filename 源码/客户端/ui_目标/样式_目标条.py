'目标条的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='goal-bar'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.dock{{ {样式({
    '盒模型':'border-box',
    '宽度':'calc(100% - var(--dsh-composer-side-clearance) - var(--dsh-composer-side-clearance) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset))',
    '外边距':'0 auto',
})} }}

{前缀}.bar{{ {样式({
    '定位':'relative','隔离':'isolate','盒模型':'border-box',
    '显示':'flex','交叉轴对齐':'center','间距':f'10{像素}',
    '宽度':'100%',
    '最大宽度':'calc(var(--dsh-composer-card-max-width) - 4 * var(--dsh-composer-dock-inset))',
    '高度':f'36{像素}','外边距':'0 auto',
    '内边距':f'4{像素} 5{像素} 4{像素} 12{像素}',
    '边框':0,
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l1)',
    '边框圆角':变量('dsw-radius-md'),
    '盒阴影':变量('dsw-elevation-panel'),
})} }}

{前缀}.bar::before{{ {样式({
    '定位':'absolute','层叠顺序':-1,'内嵌':0,
    '边框圆角':'inherit',
    '背景':变量('dsw-specific-menu'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
    '内容':"''",
    '指针事件':'none',
})} }}

{前缀}.goalGlyph{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.label{{ {样式({
    '弹性':'none','字号':f'13{像素}','行高':f'24{像素}',
    '字重':500,'颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.objective{{ {样式({
    '弹性':1,'最小宽度':0,'溢出':'hidden',
    '字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-primary-dimmed'),
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.error{{ {样式({
    '弹性':1,'最小宽度':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-state-error-primary'),
    '字号':f'12{像素}','行高':f'20{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.editBar{{ {样式({
    '高度':'auto','最小高度':f'36{像素}',
    '交叉轴对齐':'flex-end',
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
})} }}

{前缀}.actions{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'10{像素}','弹性':'none',
})} }}

{前缀}.iconBtn{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':0,
    '边框':'none','边框圆角':f'999{像素}',
    '角形状':'round',
    '背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer',
})} }}

{前缀}.iconBtn:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.iconBtn:disabled{{ {样式({
    '不透明度':0.4,'光标':'default',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'目标条样式',
}]
