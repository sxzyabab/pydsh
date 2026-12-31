'创建推荐卡片的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='creation-card'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.header{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'8{像素} 12{像素}','内边距':f'12{像素} 20{像素} 0',
    '字号':f'12{像素}','行高':1.5,'颜色':变量('dsw-alias-label-secondary'),
    '弹性换行':'wrap',
})} }}

{前缀}.heading{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
})} }}

{前缀}.infoButton{{ {样式({
    '宽度':f'28{像素}','内边距':0,'颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.info{{ {样式({
    '外边距':f'12{像素} 20{像素} 0','内边距':f'12{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-module-platform'),
    '字号':f'13{像素}','行高':1.7,'溢出换行':'anywhere',
})} }}

{前缀}.info p{{ {样式({'外边距':0})} }}

{前缀}.info p + p{{ {样式({'上外边距':f'4{像素}'})} }}

{前缀}.info strong{{ {样式({'字重':'500'})} }}

{前缀}.phase{{ {样式({'颜色':变量('dsw-alias-label-primary')})} }}

{前缀}.body{{ {样式({'内边距':f'12{像素} 20{像素} 20{像素}'})} }}

{前缀}.content{{ {样式({'上外边距':f'12{像素}'})} }}

{前缀}.contentLabel{{ {样式({
    '显示':'block','字号':f'12{像素}','行高':1.6,
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.description{{ {样式({
    '外边距':f'16{像素} 0 0','上内边距':f'12{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '字号':f'12{像素}','行高':1.6,'颜色':变量('dsw-alias-label-secondary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.footer{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'12{像素}','上外边距':f'12{像素}','弹性换行':'wrap',
})} }}

{前缀}.scope{{ {样式({
    '字号':f'12{像素}','行高':1.5,'颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.actions{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}','左外边距':'auto',
})} }}

{前缀}.status{{ {样式({
    '外边距':f'12{像素} 0 0','字号':f'12{像素}','行高':1.6,
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.controls{{ {样式({
    '显示':'flex','交叉轴对齐':'center','弹性换行':'wrap',
    '间距':f'12{像素}','上外边距':f'16{像素}','上内边距':f'16{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
})} }}

{前缀}.controls .footer{{ {样式({'外边距':'0 0 0 auto'})} }}

{前缀}.locationRow{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}','最小宽度':0,
})} }}

{前缀}.locationLabel{{ {样式({
    '字号':f'12{像素}','行高':1.6,'颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.locationButton{{ {样式({'间距':f'8{像素}','字号':f'13{像素}'})} }}

{前缀}.locationMenu{{ {样式({
    '宽度':f'264{像素}','最大宽度':f'calc(100vw - 24{像素})',
})} }}

{前缀}.locationOption{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '空白':'normal','行高':1.5,
})} }}

{前缀}.locationOption > span + span{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),'字号':f'12{像素}',
})} }}

{前缀}.customLocation{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'6{像素}',
    '弹性':'1 0 100%','最小宽度':0,
})} }}

{前缀}.customLocation textarea{{ {样式({
    '盒模型':'border-box','宽度':'100%','最小高度':f'72{像素}',
    '调整大小':'vertical','内边距':f'8{像素} 10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','字号':f'13{像素}','行高':1.7,
})} }}

{前缀}.customLocation textarea:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-alias-state-business-primary)',
    '轮廓偏移':f'1{像素}',
})} }}

{前缀}.customLocation textarea::placeholder{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'创建推荐卡片样式',
}]
