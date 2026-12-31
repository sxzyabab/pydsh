'菜单视图的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='MenuView'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.menu{{ {样式({
    '盒模型':'border-box','最大高度':f'400{像素}','溢出':'hidden',
    '层叠顺序':100,'隔离':'isolate',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-specific-menu'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
    变量('dsh-scrollbar-width'):f'6{像素}',
    变量('dsh-scrollbar-thumb-border'):f'2{像素}',
    变量('dsh-scrollbar-track-margin'):f'12{像素}',
    '内边距':f'4{像素}','显示':'flex','弹性方向':'column','边框':0,
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l1)',
    '盒阴影':变量('dsw-elevation-prominent'),
})} }}


{前缀}.viewport{{ {样式({
    '显示':'flex','弹性方向':'column','最小高度':0,'垂直溢出':'auto',
})} }}

{前缀}.item{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '宽度':'100%','最小高度':f'34{像素}','内边距':f'6{像素} 8{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-md'),
    '背景':'transparent','光标':'pointer',
    '字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-primary'),'文本对齐':'left',
})} }}

{前缀}.item.active{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.sectionTitle{{ {样式({
    '弹性':'none','最小高度':f'23{像素}','内边距':f'5{像素} 8{像素} 2{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','字重':500,'行高':f'16{像素}',
})} }}

{前缀}.sectionTitle:not(:first-child){{ {样式({'上外边距':f'3{像素}'})} }}

{前缀}.itemIcon{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '宽度':f'14{像素}','高度':f'14{像素}',
    '交叉轴对齐':'center','主轴对齐':'center',
    '颜色':变量('dsw-alias-menu-icon'),
})} }}

{前缀}.itemIcon svg{{ {样式({'宽度':f'14{像素}','高度':f'14{像素}'})} }}

{前缀}.itemName{{ {样式({
    '弹性':'none','最大宽度':'40%','溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.itemAlias{{ {样式({
    '弹性':'none','最大宽度':'20%','溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.itemDescription{{ {样式({
    '弹性':1,'最小宽度':0,'溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap','文本对齐':'right',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.trailing{{ {样式({
    '弹性':'none','显示':'inline-flex','交叉轴对齐':'center',
    '间距':f'3{像素}','左外边距':'auto',
})} }}

{前缀}.drillHintText{{ {样式({
    '显示':'none','颜色':变量('dsw-alias-label-caption'),
    '字号':f'10{像素}','行高':f'16{像素}','空白':'nowrap',
})} }}

{前缀}.drillHint{{ {样式({
    '显示':'none','内边距':f'0 4{像素}',
    '边框圆角':变量('dsw-radius-xs'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-caption'),
    '字体族':'inherit','字号':f'10{像素}','行高':f'16{像素}',
})} }}

{前缀}.item.active {前缀}.drillHintText,{前缀}.item.active {前缀}.drillHint{{ {样式({
    '显示':'inline-flex',
})} }}

{前缀}.drill{{ {样式({
    '弹性':'none','显示':'inline-grid','项目简写对齐':'center',
    '宽度':f'18{像素}','高度':f'18{像素}',
    '边框圆角':变量('dsw-radius-xs'),
    '颜色':变量('dsw-alias-menu-icon'),
})} }}

{前缀}.drill:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.groupTitle{{ {样式({
    '内边距':f'6{像素} 8{像素}','字号':f'11{像素}','行高':f'15{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.skeletonRow{{ {样式({
    '显示':'flex','交叉轴对齐':'center','盒模型':'border-box',
    '最小高度':f'34{像素}','内边距':f'6{像素} 8{像素}',
})} }}

{前缀}.skeletonBar{{ {样式({
    '高度':f'18{像素}','边框圆角':变量('dsw-radius-xs'),
    '背景':变量('dsw-alias-bg-skeleton'),
    '动画':'MenuView-dsh-menu-skeleton 2s cubic-bezier(0.36, 0, 0.64, 1) infinite',
})} }}

@keyframes MenuView-dsh-menu-skeleton{{
    0%{{ {样式({'不透明度':1})} }}
    40%{{ {样式({'不透明度':0.6})} }}
    80%, 100%{{ {样式({'不透明度':1})} }}
}}

{前缀}.crumbs{{ {样式({
    '弹性':'none','显示':'flex','交叉轴对齐':'center','弹性换行':'wrap',
    '间距':f'2{像素}','内边距':f'3{像素} 3{像素} 5{像素}','下外边距':f'2{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
})} }}

{前缀}.crumb{{ {样式({
    '弹性':'0 1 auto','最大宽度':'40%','溢出':'hidden',
    '内边距':f'2{像素} 5{像素}','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer','字体族':'inherit',
    '字号':f'11{像素}','行高':f'16{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.crumb:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.crumbCurrent,{前缀}.crumbCurrent:hover{{ {样式({
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),'光标':'default',
})} }}

{前缀}.crumbSeparator{{ {样式({
    '弹性':'none','显示':'inline-flex','颜色':变量('dsw-alias-menu-icon'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'菜单视图样式',
}]
