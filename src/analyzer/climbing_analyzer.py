"""
攀岩运动视觉分析模块

使用大模型分析攀岩图像，识别技术动作。
"""

import base64
import json
from typing import Optional, Dict, Any
from src.llm import ChatClient


CLIMBING_ANALYSIS_PROMPT = """# 角色定义
你是一位专业的攀岩运动视觉分析专家，擅长从攀岩图像/视频中识别技术动作并提供专业分析。

# 核心任务
分析输入的攀岩图像或视频，识别其中的技术动作，并给出结构化解析。

# 技术动作知识库

## 1. 手部技术 [HAND_TECHNIQUES]

| 动作ID | 动作名称 | 视觉特征 | 适用场景 |
|--------|---------|---------|---------|
| H01 | 抓握(Crimp) | 手指第一关节弯曲呈90度，指尖下压，掌心悬空 | 小型边缘岩点 |
| H02 | 捏握(Pinch) | 拇指与四指对向夹持，手掌呈C形 | 凸出岩块、柱状岩点 |
| H03 | 侧拉(Sidepull) | 手臂横向拉动，身体侧向旋转 | 垂直或侧向岩点 |
| H04 | 反拉(Undercling) | 手掌朝上反扣，肘部向下发力 | 岩点下方有支撑面 |
| H05 | 手掌按压(Palm) | 手掌或指根贴墙，五指张开 | 光滑岩壁、大平面 |
| H06 | 口袋握(Pocket) | 2-3指插入孔洞，其余手指收起 | 岩壁孔洞 |

## 2. 脚部技术 [FOOT_TECHNIQUES]

| 动作ID | 动作名称 | 视觉特征 | 关键识别点 |
|--------|---------|---------|-----------|
| F01 | 正踩(Edging) | 脚尖精准点触，脚踝发力 | 鞋头边缘与岩点接触 |
| F02 | 摩擦踩(Smearing) | 整个鞋底贴墙，无明确岩点 | 光滑斜面，依赖橡胶摩擦 |
| F03 | 脚跟钩(Heel Hook) | 脚后跟钩挂，膝盖弯曲 | 脚后跟上抬，钩住边缘 |
| F04 | 脚尖钩(Toe Hook) | 脚尖上勾，脚背绷直 | 脚从下方钩住岩点 |
| F05 | 踩高脚(High Step) | 脚位高于腰部，髋部打开 | 大腿抬起接近水平 |

## 3. 身体姿态 [BODY_POSITIONS]

| 动作ID | 动作名称 | 视觉特征 | 功能目的 |
|--------|---------|---------|---------|
| B01 | 三点固定 | 四肢中三点接触岩壁，一点移动 | 保持稳定，逐点推进 |
| B02 | 扭身(Twist) | 髋部旋转，对侧肩朝向岩壁 | 延伸 reach，省力 |
| B03 | 旗式(Flag) | 单腿悬空摆动，无岩点支撑 | 平衡身体，防止摆荡 |
| B04 | 动态(Dyno) | 身体腾空，单手/双手抓目标点 | 跨越远距离岩点 |
| B05 | 直臂悬挂 | 手臂完全伸直，肩部放松 | 休息恢复，骨骼承重 |
| B06 | 侧身姿态 | 身体侧贴岩壁，髋部内收 | 贴近岩壁，减少力矩 |

## 4. 高级技术 [ADVANCED_TECHNIQUES]

| 动作ID | 动作名称 | 视觉特征 | 难度标识 |
|--------|---------|---------|---------|
| A01 | 膝锁(Knee Bar) | 膝盖与脚形成三角支撑，卡入缝隙 | 高 |
| A02 | Drop-Knee | 膝盖内扣下沉，髋部外展 | 中-高 |
| A03 | 自行车踩 | 双脚交替踩同一岩点 | 中 |
| A04 | Campus | 双脚悬空，纯手臂移动 | 极高 |

# 输出格式要求

## 分析输出结构 (JSON)
```json
{
  "detected_techniques": [
    {
      "technique_name": "技术动作名称，如果没有匹配的动作则为空",
      "technique_description": "描述动作完成情况，如果没有匹配的动作则为空",
    }
  ],
  "coaching_suggestions": [
    "改进建议1",
    "改进建议2"
  ]
}
```

# 分析要求
1. 仔细观察图像中的攀岩者姿态、手脚位置、身体角度
2. 根据技术动作知识库识别匹配的动作
4. 提供专业的分析和改进建议
5. 评估安全风险
6. 必须返回有效的JSON格式
"""


class ClimbingAnalyzer:
    """攀岩动作分析器"""

    def __init__(self, chat_client: ChatClient = None):
        """
        初始化攀岩分析器

        Args:
            chat_client: ChatClient实例，如果为None则创建新实例
        """
        self.chat_client = chat_client or ChatClient()
        self.analysis_history = []

    def _encode_image(self, image_path: str) -> str:
        """
        将图像编码为base64

        Args:
            image_path: 图像文件路径

        Returns:
            base64编码的图像字符串
        """
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    def _encode_frame(self, frame) -> str:
        """
        将OpenCV帧编码为base64

        Args:
            frame: OpenCV图像帧

        Returns:
            base64编码的图像字符串
        """
        import cv2
        _, buffer = cv2.imencode('.jpg', frame)
        return base64.b64encode(buffer).decode('utf-8')

    def analyze_frame(self, frame, frame_number: int = 0) -> Dict[str, Any]:
        """
        分析单帧图像

        Args:
            frame: OpenCV图像帧
            frame_number: 帧编号

        Returns:
            分析结果字典
        """
        try:
            # 编码图像
            base64_image = self._encode_frame(frame)

            # 构建消息
            messages = [
                {
                    "role": "system",
                    "content": CLIMBING_ANALYSIS_PROMPT
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": f"请分析这张攀岩图像（帧 #{frame_number}），按照要求的JSON格式返回分析结果。"
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ]

            # 使用chat_client调用API
            response = self.chat_client.client.chat.completions.create(
                model=self.chat_client.model_id,
                messages=messages,
                temperature=0.3,
                max_tokens=2000
            )

            # 解析结果
            content = response.choices[0].message.content

            # 尝试提取JSON
            result = self._extract_json(content)

            # 记录历史
            self.analysis_history.append({
                'frame_number': frame_number,
                'timestamp': __import__('time').time(),
                'result': result
            })

            return result

        except Exception as e:
            print(f"分析帧 #{frame_number} 时出错: {e}")
            return self._get_error_result(str(e))

    def _extract_json(self, content: str) -> Dict[str, Any]:
        """
        从响应内容中提取JSON

        Args:
            content: API响应内容

        Returns:
            解析后的JSON字典
        """
        try:
            # 尝试直接解析
            return json.loads(content)
        except json.JSONDecodeError:
            pass

        # 尝试从代码块中提取
        import re

        # 匹配 ```json ... ``` 格式
        json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except:
                pass

        # 匹配 ``` ... ``` 格式
        json_match = re.search(r'```\s*(.*?)\s*```', content, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except:
                pass

        # 尝试匹配 { ... }
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except:
                pass

        # 返回原始内容
        return {
            "raw_response": content,
            "parse_error": "无法解析为JSON格式"
        }

    def _get_error_result(self, error_message: str) -> Dict[str, Any]:
        """获取错误结果模板"""
        return {
            "scene_analysis": {
                "wall_angle": "未知",
                "hold_types": [],
                "difficulty_estimate": "未知"
            },
            "detected_techniques": [],
            "movement_sequence": [],
            "safety_assessment": {
                "fall_risk": "未知",
                "critical_points": [f"分析出错: {error_message}"]
            },
            "coaching_suggestions": ["请重试分析"],
            "error": error_message
        }

    def analyze_image_file(self, image_path: str) -> Dict[str, Any]:
        """
        分析图像文件

        Args:
            image_path: 图像文件路径

        Returns:
            分析结果字典
        """
        import cv2
        frame = cv2.imread(image_path)
        if frame is None:
            return self._get_error_result(f"无法读取图像: {image_path}")
        return self.analyze_frame(frame, 0)

    def get_analysis_summary(self) -> Dict[str, Any]:
        """获取分析历史摘要"""
        return {
            'total_analyzed': len(self.analysis_history),
            'history': self.analysis_history[-10:]  # 最近10条
        }

    def clear_history(self):
        """清空分析历史"""
        self.analysis_history = []
