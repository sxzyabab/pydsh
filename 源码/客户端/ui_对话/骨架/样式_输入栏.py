'输入栏的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='input-bar'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
@font-face{{
    font-family: 'DshChipCell';
    src: url('data:font/ttf;base64,AAEAAAAKAIAAAwAgT1MvMkT8SmIAAAEoAAAAYGNtYXAADQBPAAABkAAAADRnbHlmAAAAAAAAAcwAAAABaGVhZCwtPGoAAACsAAAANmhoZWEDIg7bAAAA5AAAACRobXR4EZQAAAAAAYgAAAAIbG9jYQAAAAAAAAHEAAAABm1heHAAAwACAAABCAAAACBuYW1lvljk2gAAAdAAAABscG9zdNNweNQAAAI8AAAALQABAAAAAQAAdia1tV8PPPUAAwPoAAAAAOaLfcUAAAAA5ot9xQAAAAAAAAAAAAAAAwACAAAAAAAAAAEAAAMg/zgAAA+gAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAACAAEAAAACAAAAAAAAAAAAAgAAAAAAAAAAAAAAAAAAAAAAAwjKAZAABQAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACAAAAAAPz8/PwAA//z//AMg/zgAAAMgAMgAAAAAAAAAAAAAAAAAAAAgAAAB9AAAD6AAAAAAAAIAAAADAAAAFAADAAEAAAAUAAQAIAAAAAQABAABAAD//P//AAD//P//AAUAAQAAAAAAAAAAAAAAAAAAAAAAAAAEADYAAQAAAAAAAQALAAAAAQAAAAAAAgAHAAsAAwABBAkAAQAWABIAAwABBAkAAgAOAChEc2hDaGlwQ2VsbFJlZ3VsYXIARABzAGgAQwBoAGkAcABDAGUAbABsAFIAZQBnAHUAbABhAHIAAgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACAAABAgZvYmpyZXAAAAA=') format('truetype');
}}

{前缀}.root{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'center',
    '内边距':'0 var(--dsh-composer-side-clearance) 8px',
})} }}

{前缀}.hero{{ {样式({
    '内边距':'0 var(--dsh-composer-side-clearance)',
})} }}

{前缀}.notice{{ {样式({
    '宽度':'100%','最大宽度':变量('dsh-composer-card-max-width'),
    '下外边距':f'6{像素}','内边距':f'4{像素} 8{像素}','边框圆角':f'8{像素}',
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.noticeError{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover-danger'),
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.card{{ {样式({
    '盒模型':'border-box','定位':'relative','显示':'flex','弹性方向':'column',
    '间距':f'12{像素}','宽度':'100%',
    '最大宽度':变量('dsh-composer-card-max-width'),
    '上内边距':f'10{像素}',
    '边框':f'1{像素} solid var(--dsw-alias-border-l2-darkmode-thin)',
    '边框圆角':f'22{像素}',
    '背景':变量('dsw-specific-input-major'),
    '盒阴影':变量('dsw-shadow-lv2'),
    '字号':f'16{像素}','行高':f'24{像素}',
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
})} }}

{前缀}.cardWorkspaceTrigger{{ {样式({
    '边框颜色':'transparent','光标':'pointer',
})} }}

{前缀}.cardWorkspaceTrigger::after{{ {样式({
    '内容':"''",'定位':'absolute','内嵌':f'-1{像素}','边框圆角':f'22{像素}',
    '背景':变量('dsw-alias-border-l4'),
    '过渡':f'background-color {100*毫秒} ease',
    '-webkit-mask':"url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'%3E%3Crect width='100%25' height='100%25' fill='none' rx='22' ry='22' stroke='black' stroke-width='2' stroke-dasharray='4 4'/%3E%3C/svg%3E\")",
    'mask':"url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'%3E%3Crect width='100%25' height='100%25' fill='none' rx='22' ry='22' stroke='black' stroke-width='2' stroke-dasharray='4 4'/%3E%3C/svg%3E\")",
    '指针事件':'none',
})} }}

{前缀}.cardWorkspaceTrigger :disabled{{ {样式({'指针事件':'none'})} }}

{前缀}.cardWorkspaceTrigger:hover::after{{ {样式({
    '背景':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.accessory{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '内边距':f'10{像素} 12{像素} 0',
})} }}

{前缀}.attachments{{ {样式({
    '最小宽度':0,'内边距':f'4{像素} 12{像素} 0',
})} }}

{前缀}.overlayAnchor{{ {样式({
    '定位':'absolute','内嵌':'0 0 auto','高度':0,
})} }}

{前缀}.scroll{{ {样式({
    '最大高度':变量('dsh-composer-text-max-height'),'垂直溢出':'auto',
})} }}

{前缀}.grow{{ {样式({'定位':'relative'})} }}

{前缀}.backdrop{{ {样式({
    '定位':'absolute','内嵌':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-primary'),'指针事件':'none',
})} }}

{前缀}.hlToken{{ {样式({
    '背景颜色':'transparent','颜色':变量('dsw-alias-state-warn-label'),
})} }}

{前缀}.hlSegment{{ {样式({
    '边框圆角':f'4{像素}','背景颜色':'transparent','颜色':'transparent',
})} }}

{前缀}.hint{{ {样式({'颜色':变量('dsw-alias-label-caption')})} }}

{前缀}.pending{{ {样式({
    '宽度':f'8{像素}','高度':f'8{像素}','边框圆角':'50%','角形状':'round',
    '背景':变量('dsw-alias-state-business-primary'),
    '动画':'input-bar-input-pending 1s ease-in-out infinite alternate',
})} }}

@keyframes input-bar-input-pending{{
    from{{ {样式({'不透明度':0.35})} }}
    to{{ {样式({'不透明度':1})} }}
}}

{前缀}.input{{ {样式({
    '定位':'absolute','内嵌':0,'宽度':'100%','高度':'100%',
    '调整大小':'none','溢出':'hidden','边框':'none','轮廓':'none',
    '背景':'transparent','颜色':'transparent',
    '光标颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.input,{前缀}.mirror,{前缀}.backdrop{{ {样式({
    '盒模型':'border-box',
    '内边距':f'4{像素} 12{像素} 0 16{像素}',
    '字体族':"'DshChipCell', var(--dsw-font-family)",
    '字号':'inherit','行高':'inherit',
    '空白':'pre-wrap','断词':'break-word','溢出换行':'anywhere',
})} }}

{前缀}.input::placeholder{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),'用户选择':'none',
})} }}

{前缀}.input:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'not-allowed',
})} }}

{前缀}.input[aria-haspopup='menu']{{ {样式({'光标':'pointer'})} }}

{前缀}.mirror{{ {样式({
    '可见性':'hidden','指针事件':'none',
})} }}

{前缀}.hero {前缀}.mirror{{ {样式({'最小高度':f'52{像素}'})} }}

{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'12{像素}','内边距':f'2{像素} 8{像素} 6{像素}','最小宽度':0,
    '容器类型':'inline-size',
})} }}

{前缀}.tools,{前缀}.modes,{前缀}.trailing{{ {样式({
    '显示':'flex','交叉轴对齐':'center','最小宽度':0,
})} }}

{前缀}.tools{{ {样式({'间距':f'16{像素}'})} }}

{前缀}.modes{{ {样式({'间距':f'12{像素}'})} }}

{前缀}.trailing{{ {样式({'弹性':'none','间距':f'12{像素}'})} }}

{前缀}.add{{ {样式({
    '显示':'grid','项目简写对齐':'center','弹性':'none',
    '宽度':f'32{像素}','高度':f'32{像素}','边框':'none',
    '边框圆角':f'999{像素}','角形状':'round','背景':变量('dsw-specific-selector'),
    '颜色':变量('dsw-alias-label-primary'),'光标':'pointer',
})} }}

@media (hover: hover){{
    {前缀}.add:hover:not(:disabled){{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover-solid'),
    })} }}
}}

{前缀}.add:disabled{{ {样式({'不透明度':0.5,'光标':'default'})} }}

/* 计划/只读/模型：原生 select，收起时按标签钮画，13/20 次级色配 12px 折角 */
{前缀}.select{{ {样式({
    '最大宽度':f'220{像素}','高度':f'28{像素}',
    '内边距':f'0 20{像素} 0 8{像素}','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '轮廓':'none','背景颜色':'transparent',
    '背景图像':"url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12' fill='none'%3E%3Cpath d='M3 4.5L6 7.5L9 4.5' stroke='%2381858C' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E\")",
    '背景重复':'no-repeat','背景位置':'right 4px center','背景尺寸':f'12{像素} 12{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'13{像素}','行高':f'20{像素}','字重':500,
    '空白':'nowrap','光标':'pointer','外观':'none',
})} }}

@media (hover: hover){{
    {前缀}.select:hover:not(:disabled){{ {样式({
        '背景颜色':变量('dsw-alias-interactive-bg-hover'),
    })} }}
}}

{前缀}.select:disabled{{ {样式({'不透明度':0.5,'光标':'default'})} }}

/* 发送钮在深浅两套里都保持语义主色填充，字色用 on-color 而不是前景色令牌，
   蓝色填充上的箭头才一直是白的。按钮与附件钮同径同轴 */
{前缀}.primary{{ {样式({
    '显示':'grid','项目简写对齐':'center','弹性':'none',
    '宽度':f'32{像素}','高度':f'32{像素}','边框':'none',
    '边框圆角':f'999{像素}','角形状':'round','背景':变量('dsw-alias-button-info-fill'),
    '颜色':变量('dsw-alias-label-on-color'),'光标':'pointer',
    '过渡':f'background-color {100*毫秒} ease',
})} }}

@media (hover: hover){{
    {前缀}.primary:hover:not(:disabled){{ {样式({
        '背景':变量('dsw-alias-button-info-hover'),
    })} }}
}}

{前缀}.primary:disabled{{ {样式({'不透明度':0.4,'光标':'default'})} }}

/* 发送中：消息等宿主接受，圆圈保满不要褪色，箭头的位置换成一段转弧 */
{前缀}.primary[data-sending]:disabled{{ {样式({'不透明度':1,'光标':'progress'})} }}

{前缀}.retry{{ {样式({
    '左外边距':f'8{像素}','内边距':f'1{像素} 8{像素}',
    '边框':f'1{像素} solid currentColor','边框圆角':f'4{像素}',
    '背景':'transparent','颜色':'inherit','字号':f'12{像素}','光标':'pointer',
})} }}

{前缀}.textRef{{ {样式({
    '背景颜色':'transparent','颜色':变量('dsw-alias-state-business-primary'),
    '盒装饰断裂':'clone','-webkit-box-decoration-break':'clone',
})} }}

{前缀}.textRef:after{{ {样式({'显示':'none'})} }}

{前缀}.chip{{ {样式({
    '定位':'relative','边框圆角':f'6{像素}',
    '背景':'rgba(97, 135, 216, 0.22)',
})} }}

{前缀}.chip::before{{ {样式({
    '内容':"'\\FFFC'",'颜色':'transparent',
})} }}

{前缀}.chipLabel{{ {样式({
    '定位':'absolute','左':'50%','上':'50%',
    '宽度':'calc(100% / 0.72 - 10px)',
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '溢出':'hidden','颜色':变量('dsw-alias-label-primary'),
    '空白':'nowrap','变换':'translate(-50%, -50%) scale(0.72)',
})} }}

{前缀}.chipInvalid{{ {样式({
    '背景':'rgba(216, 97, 97, 0.2)',
    '文本装饰':'line-through','不透明度':0.7,
})} }}

{前缀}.输入卡 textarea{前缀}.草稿{{ {样式({
    '盒模型':'border-box','显示':'block','宽度':'100%',
    '最小高度':f'52{像素}','外边距':0,'调整大小':'none',
    '边框':'none','轮廓':'none','背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),
    '光标颜色':变量('dsw-alias-state-business-primary'),
    '字体':'inherit','内边距':f'8{像素} 16{像素} 0',
})} }}

{前缀}.输入卡 textarea{前缀}.草稿::placeholder{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'输入栏样式',
}]
