'打开目标按钮的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='OpenTargetButton'
前缀=f'[data-dsh-css="{样式模块}"]'

#坐进文档头 24px 控件行：细线胶囊、12px 标签、窄箭头半边
样式文本=f'''
{前缀}.menuAnchor{{ {样式({
    '显示':'inline-flex','弹性':'none','自身交叉轴对齐':'center',
})} }}

{前缀}.split{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'stretch','盒模型':'border-box',
    '高度':f'24{像素}','溢出':'hidden',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-sm'),
    '字体族':变量('dsw-font-family'),
})} }}

{前缀}.main,{前缀}.chevron{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '边框':0,'背景':'none',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'11{像素}','行高':f'16{像素}',
    '空白':'nowrap','光标':'pointer',
})} }}

{前缀}.main{{ {样式({
    '间距':f'4{像素}','内边距':f'3{像素} 5{像素}',
})} }}

{前缀}.chevron{{ {样式({
    '内边距':f'3{像素} 4{像素} 3{像素} 3{像素}',
    '左边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.main:hover:not(:disabled),{前缀}.main:focus-visible,{前缀}.chevron:hover:not(:disabled),{前缀}.chevron:focus-visible{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

/* 待定只禁用点击，不改外观；悬停反馈暂停 */
{前缀}.main:disabled,{前缀}.chevron:disabled{{ {样式({
    '光标':'default',
})} }}

{前缀}.appIcon{{ {样式({
    '对象适应':'contain',
})} }}

/* 不可用预览用同款动作做成带标签的大按钮 */
{前缀}.split[data-size='large']{{ {样式({
    '高度':f'36{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '边框颜色':变量('dsw-alias-border-l2'),
})} }}

{前缀}.split[data-size='large'] .main{{ {样式({
    '间距':f'6{像素}','内边距':f'6{像素} 14{像素}','字号':f'14{像素}',
})} }}

{前缀}.split[data-size='large'] .chevron{{ {样式({
    '内边距':f'6{像素} 10{像素}',
})} }}

{前缀}.skeleton{{ {样式({
    '显示':'inline-block','弹性':'none',
    '边框圆角':变量('dsw-radius-xs'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'打开目标按钮样式',
}]
