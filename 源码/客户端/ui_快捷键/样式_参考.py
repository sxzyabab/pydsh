'快捷键参考的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='shortcuts-reference'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.setting,{前缀}.row,{前缀}.binding{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'8{像素}',
})} }}

{前缀}.setting{{ {样式({
    '盒模型':'border-box','最小高度':f'60{像素}',
    '内边距':f'16{像素} 0',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.settingText{{ {样式({
    '弹性':1,'最小宽度':0,'显示':'flex','弹性方向':'column',
    '间距':f'4{像素}','右内边距':f'48{像素}',
})} }}

{前缀}.settingTitle{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'14{像素}','行高':f'22{像素}',
})} }}

{前缀}.settingDescription{{ {样式({
    '外边距':0,'颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.button{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '弹性收缩':0,'高度':f'36{像素}',
    '最小宽度':f'90{像素}','最大宽度':f'280{像素}',
    '内边距':f'0 14{像素}','边框':'none',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-module-platform'),
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','字号':f'14{像素}','行高':f'22{像素}',
    '光标':'pointer','空白':'nowrap',
})} }}

{前缀}.button:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.dialog{{ {样式({
    '盒模型':'border-box','宽度':'min(480px, 100%)',
    '高度':f'600{像素}','最大高度':'calc(100dvh - 108px)',
    '内边距':0,'间距':0,'变换':'translateY(30px)',
    '边框圆角':f'24{像素}',
    '盒阴影':'0 0 1px rgba(0, 0, 0, 0.2), 0 0 4px rgba(0, 0, 0, 0.02), 0 12px 32px rgba(0, 0, 0, 0.08)',
})} }}

{前缀}.dialog:focus{{ {样式({'轮廓':'none'})} }}

{前缀}.contents{{ {样式({
    '显示':'flex','弹性方向':'column','弹性':1,'最小高度':0,
})} }}

{前缀}.header{{ {样式({
    '定位':'relative','弹性':f'0 0 46{像素}',
    '内边距':f'22{像素} 54{像素} 0 24{像素}','盒模型':'border-box',
})} }}

{前缀}.title{{ {样式({
    '外边距':0,'颜色':变量('dsw-alias-label-primary'),
    '字号':f'16{像素}','行高':f'24{像素}','字重':500,
})} }}

{前缀}.close{{ {样式({
    '定位':'absolute','上':f'20{像素}','右':f'14{像素}',
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':f'6{像素}',
    '边框':0,'边框圆角':f'28{像素}',
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '光标':'pointer',
})} }}

{前缀}.close:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.searchRow{{ {样式({
    '盒模型':'border-box','弹性':f'0 0 60{像素}',
    '显示':'flex','交叉轴对齐':'center',
    '内边距':f'14{像素} 20{像素} 10{像素}',
})} }}

{前缀}.searchField{{ {样式({
    '盒模型':'border-box','显示':'flex','交叉轴对齐':'center',
    '间距':f'8{像素}','宽度':'100%','高度':f'36{像素}',
    '内边距':f'8{像素} 14{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'12{像素}',
    '背景':变量('dsw-alias-markdown-code-block'),
})} }}

{前缀}.searchIcon{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.search{{ {样式({
    '宽度':'100%','最小宽度':0,'内边距':0,'边框':0,
    '轮廓':'none','背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','字号':f'13{像素}','行高':f'18{像素}',
})} }}

{前缀}.search::placeholder{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'不透明度':1,
})} }}

{前缀}.list{{ {样式({
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
    '弹性':1,'最小高度':0,'垂直溢出':'auto',
    '过度滚动行为':'contain','内边距':f'0 16{像素} 18{像素}',
})} }}

{前缀}.footer{{ {样式({
    '弹性':'none','显示':'flex','交叉轴对齐':'center',
    '主轴对齐':'space-between','间距':f'12{像素}',
    '最小高度':f'52{像素}','内边距':f'0 24{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.resetAll{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'8{像素}',
    '内边距':f'6{像素} 0','边框':0,'边框圆角':f'4{像素}',
    '背景':'transparent','颜色':变量('dsw-alias-label-secondary'),
    '字体':'inherit','光标':'pointer',
})} }}

{前缀}.resetAll:enabled:hover{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.resetAll:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.resetAll:disabled{{ {样式({
    '光标':'default','不透明度':0.45,
})} }}

{前缀}.modifiedCount{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.group{{ {样式({
    '外边距':f'18{像素} 8{像素} 4{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}','字重':400,
})} }}

{前缀}.rows{{ {样式({
    '内边距':0,'外边距':0,'列表样式':'none',
})} }}

{前缀}.row{{ {样式({
    '定位':'relative','边框圆角':变量('dsw-radius-md'),
    '盒模型':'border-box','最小高度':f'42{像素}',
    '内边距':f'8{像素}','颜色':变量('dsw-alias-label-primary'),
    '字号':f'13{像素}','行高':f'18{像素}',
})} }}

{前缀}.binding{{ {样式({
    '定位':'relative','弹性收缩':0,'指针事件':'none',
})} }}

{前缀}.binding:has(.inlineEditor){{ {样式({
    '指针事件':'auto',
})} }}

{前缀}.commandLabel{{ {样式({
    '定位':'relative','指针事件':'none','最小宽度':0,
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.hint{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

p{前缀}.hint{{ {样式({'外边距':f'6{像素} 0'})} }}

/* 键盘焦点露出动作，不保留鼠标悬停态 */
{前缀}.rowActions{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'20{像素}','高度':f'26{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),'不透明度':0,
})} }}

{前缀}.row:hover .rowActions,{前缀}.row:has(:focus-visible) .rowActions{{ {样式({
    '不透明度':1,
})} }}

{前缀}.inlineAction:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}','边框圆角':f'4{像素}',
})} }}

{前缀}.rowButton{{ {样式({
    '定位':'absolute','内嵌':0,'宽度':'100%','高度':'100%',
    '边框':0,'边框圆角':'inherit','背景':'transparent','光标':'pointer',
})} }}

{前缀}.row:has(.rowButton:enabled):hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.rowButton:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-1{像素}',
})} }}

{前缀}.binding .keyBadge{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.binding .fixedKeyBadge{{ {样式({
    '高度':f'26{像素}','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.keyBadge{{ {样式({
    '盒模型':'border-box','主轴对齐':'center','高度':f'26{像素}',
    '内边距':f'0 12{像素}','边框圆角':f'10{像素}',
    '背景':变量('dsw-alias-bg-module-platform'),
})} }}

{前缀}.unbound{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '盒模型':'border-box','高度':f'26{像素}',
    '内边距':f'6{像素} 16{像素}','边框圆角':f'10{像素}',
    '背景':变量('dsw-alias-bg-module-platform'),
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'14{像素}','空白':'nowrap',
})} }}

{前缀}.inlineEditor{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'flex-end',
    '间距':f'6{像素}',
})} }}

{前缀}.binding:has(.inlineEditor){{ {样式({
    '最大宽度':'100%',
})} }}

{前缀}.inlineControls{{ {样式({
    '显示':'flex','主轴对齐':'flex-end','交叉轴对齐':'center',
    '间距':f'8{像素}',
})} }}

{前缀}.inlineAction{{ {样式({
    '内边距':0,'边框':0,'背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':'inherit','字号':f'12{像素}','行高':f'18{像素}',
    '空白':'nowrap','光标':'pointer',
})} }}

{前缀}.recorder{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '盒模型':'border-box','最小宽度':f'96{像素}','高度':f'26{像素}',
    '内边距':f'3{像素} 14{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':f'10{像素}',
    '背景':变量('dsw-alias-bg-module-platform'),
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':'inherit','字号':f'12{像素}','行高':f'18{像素}',
    '空白':'nowrap','光标':'pointer',
})} }}

{前缀}.recorder:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.recorder.invalid{{ {样式({
    '边框':f'1{像素} solid var(--dsw-alias-state-error-primary)',
    '盒阴影':'none',
})} }}

{前缀}.recorded{{ {样式({
    '高度':'auto','内边距':0,'背景':'transparent','颜色':'inherit',
})} }}

{前缀}.review{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'flex-end',
    '间距':f'4{像素}','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.toastSuccess{{ {样式({
    '颜色':变量('dsw-alias-state-success-secondary'),
})} }}

{前缀}.toastError{{ {样式({
    '颜色':变量('dsw-alias-state-warn-secondary'),
})} }}

{前缀}.srOnly{{ {样式({
    '定位':'absolute','宽度':f'1{像素}','高度':f'1{像素}',
    '内边距':0,'外边距':f'-1{像素}','溢出':'hidden',
    '裁剪路径':'inset(50%)','空白':'nowrap','边框':0,
})} }}

@media (hover: none){{
    {前缀}.rowActions{{ {样式({'不透明度':1})} }}
}}

{前缀}.button:disabled,{前缀}.rowButton:disabled,{前缀}.inlineAction:disabled,{前缀}.recorder[aria-disabled="true"]{{ {样式({
    '光标':'default','不透明度':0.45,
})} }}

{前缀}.search::-webkit-search-cancel-button{{ {样式({
    '-webkit-appearance':'none',
})} }}

{前缀}.clearSearch{{ {样式({
    '盒模型':'border-box','显示':'inline-flex','交叉轴对齐':'center',
    '主轴对齐':'center','弹性':'none',
    '宽度':f'16{像素}','高度':f'16{像素}','内边距':0,
    '边框':f'0.5{像素} solid var(--dsw-alias-label-tertiary)',
    '边框圆角':'50%','角形状':'round','背景':'transparent',
    '颜色':变量('dsw-alias-label-secondary'),'光标':'pointer',
})} }}

{前缀}.clearSearch:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.clearSearch:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'快捷键参考样式',
}]
