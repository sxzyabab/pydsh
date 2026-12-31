'终端体的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,秒,字号倍,数字宽

__all__=['样式模块','所有样式']

样式模块='终端体'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column','盒模型':'border-box',
    '高度':'100%','最小高度':0,'上内边距':f'8{像素}',
    '颜色':变量('dsw-alias-label-primary'),'字号':f'13{像素}',
})} }}

{前缀}.screen{{ {样式({
    '弹性':1,'最小高度':0,'最小宽度':0,'溢出':'hidden','内边距':f'8{像素}',
    '颜色':变量('dsw-alias-label-primary'),'背景':变量('dsw-alias-bg-base'),
})} }}

{前缀}.status{{ {样式({
    '显示':'flex','弹性换行':'wrap','交叉轴对齐':'center',
    '间距':f'8{像素}','内边距':f'5{像素} 12{像素}',
    '背景':变量('dsw-alias-bg-l2'),
})} }}

{前缀}.error{{ {样式({
    '外边距':0,'内边距':f'10{像素} 12{像素}','溢出换行':'anywhere',
    '颜色':变量('dsw-alias-label-primary'),'背景':变量('dsw-alias-bg-l2'),
})} }}

{前缀}.empty{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column','交叉轴对齐':'center',
    '主轴对齐':'center','间距':f'16{像素}','最小高度':0,
    '内边距':f'24{像素}','溢出':'auto','文本对齐':'center',
})} }}

{前缀}.emptyMessage{{ {样式({
    '最大宽度':f'28{数字宽}','外边距':0,'行高':1.6,'溢出换行':'anywhere',
})} }}

{前缀}.actionIcon{{ {样式({'显示':'flex'})} }}

/* 光标颜色跟着所在格子走，所以用变量而不是固定色 */
{前缀}.cursor{{ {样式({
    '显示':'inline-block','宽度':f'0.6{字号倍}','高度':f'1.2{字号倍}',
    '垂直对齐':'text-bottom',
    '背景':变量('terminal-cursor'),
    '颜色':变量('terminal-cursor-accent'),
    '动画':f'终端体-terminal-cursor-blink 1{秒} step-end infinite',
})} }}

@keyframes 终端体-terminal-cursor-blink{{
    0%{{ {样式({
        '背景颜色':变量('terminal-cursor'),'颜色':变量('terminal-cursor-accent'),
    })} }}
    50%{{ {样式({
        '背景颜色':变量('terminal-cursor-cell-background'),
        '颜色':变量('terminal-cursor-cell-foreground'),
    })} }}
}}

/* 自带屏幕：视口、行容器、隐藏输入与光标块 */
{前缀}.viewport{{ {样式({
    '弹性':1,'最小高度':0,'溢出':'auto',
})} }}

{前缀}.lines{{ {样式({
    '空白':'pre','字体族':'ui-monospace, SFMono-Regular, Menlo, monospace',
})} }}

{前缀}.line{{ {样式({'最小高度':f'1.4{字号倍}'})} }}

{前缀}.input{{ {样式({
    '定位':'absolute','左':f'-9999{像素}','宽度':f'1{像素}','高度':f'1{像素}','不透明度':0,
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'终端体样式',
}]
