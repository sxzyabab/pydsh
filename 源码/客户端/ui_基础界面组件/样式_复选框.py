'复选框的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='checkbox'
前缀=f'[data-dsh-css="{样式模块}"]'

#自绘框：原生控件外观关掉，描边、选中填充、勾与半选横线全部由本表画。
#勾与横线是压在输入框上的兄弟节点，靠 :checked 与 :indeterminate 切换可见
样式文本=f'''
{前缀}.checkbox{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center',
    '间距':f'8{像素}','字号':f'14{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-primary'),'光标':'pointer',
})} }}

/* 输入框与两个标记共用的定位盒 */
{前缀}.control{{ {样式({
    '定位':'relative','显示':'inline-flex','弹性':'none',
})} }}

{前缀}.checkbox input{{ {样式({
    '外观':'none','盒模型':'border-box','弹性':'0 0 auto',
    '宽度':f'16{像素}','高度':f'16{像素}','外边距':0,
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-xs'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '光标':'inherit',
})} }}

{前缀}.checkbox input:checked,{前缀}.checkbox input:indeterminate{{ {样式({
    '边框颜色':变量('dsw-alias-button-primary-fill'),
    '背景':变量('dsw-alias-button-primary-fill'),
})} }}

/* 勾：居中压在输入框上，只有选中且不是半选时出现 */
{前缀}.mark{{ {样式({
    '定位':'absolute','内嵌':0,'外边距':'auto',
    '显示':'flex','宽度':f'12{像素}','高度':f'12{像素}',
    '可见性':'hidden','指针事件':'none',
    '颜色':变量('dsw-alias-label-primary-foreground'),
})} }}

{前缀}.checkbox input:checked:not(:indeterminate) + {前缀}.mark{{ {样式({
    '可见性':'visible',
})} }}

/* 半选：一条 8×2 的横线 */
{前缀}.dash{{ {样式({
    '定位':'absolute','内嵌':0,'外边距':'auto',
    '宽度':f'8{像素}','高度':f'2{像素}',
    '边框圆角':f'1{像素}','可见性':'hidden','指针事件':'none',
    '背景':变量('dsw-alias-label-primary-foreground'),
})} }}

{前缀}.checkbox input:indeterminate ~ {前缀}.dash{{ {样式({
    '可见性':'visible',
})} }}

/* 强制配色下交还原生外观，自绘的勾与横线让位 */
@media (forced-colors: active){{
    {前缀}.checkbox input{{ {样式({'外观':'auto'})} }}
    {前缀}.checkbox input:checked:not(:indeterminate) + {前缀}.mark,
    {前缀}.checkbox input:indeterminate ~ {前缀}.dash{{ {样式({'可见性':'hidden'})} }}
}}

{前缀}.checkbox input:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.checkbox:has(input:disabled){{ {样式({
    '光标':'default','不透明度':0.5,
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'复选框样式',
}]
