/* TFLite Micro wrapper for the L1 motion int8 MLP. */
#include "l1_motion_model.h"
#include "l1_tinyml_model.h"

#include <math.h>
#include <stdint.h>

#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/micro/schema/schema_generated.h"

namespace {
constexpr int kTensorArenaSize = 8192;
uint8_t g_tensor_arena[kTensorArenaSize];

const tflite::Model *g_model = nullptr;
tflite::MicroInterpreter *g_interpreter = nullptr;
TfLiteTensor *g_input = nullptr;
TfLiteTensor *g_output = nullptr;
bool g_ready = false;
}  // namespace

extern "C" int l1_model_init(void)
{
    if (g_ready) {
        return 0;
    }
    g_model = tflite::GetModel(g_l1_model_tflite);
    if (g_model->version() != TFLITE_SCHEMA_VERSION) {
        return -1;
    }

    static tflite::MicroMutableOpResolver<2> resolver;
    if (resolver.AddFullyConnected() != kTfLiteOk) {
        return -1;
    }
    if (resolver.AddLogistic() != kTfLiteOk) {
        return -1;
    }

    static tflite::MicroInterpreter static_interpreter(
        g_model, resolver, g_tensor_arena, kTensorArenaSize);
    g_interpreter = &static_interpreter;
    if (g_interpreter->AllocateTensors() != kTfLiteOk) {
        return -1;
    }
    g_input = g_interpreter->input(0);
    g_output = g_interpreter->output(0);
    if (!g_input || !g_output ||
        g_input->type != kTfLiteInt8 || g_output->type != kTfLiteInt8) {
        return -1;
    }
    g_ready = true;
    return 0;
}

extern "C" float l1_model_infer(const float features[9])
{
    if (!g_ready && l1_model_init() != 0) {
        return -1.0f;
    }

    const float in_scale = g_input->params.scale;
    const int in_zp = g_input->params.zero_point;
    for (int i = 0; i < L1_MODEL_FEATURE_COUNT; i++) {
        float z = (features[i] - g_l1_feature_mean[i]) / g_l1_feature_scale[i];
        long q = lroundf(z / in_scale) + in_zp;
        if (q < -128) q = -128;
        if (q > 127) q = 127;
        g_input->data.int8[i] = (int8_t)q;
    }

    if (g_interpreter->Invoke() != kTfLiteOk) {
        return -1.0f;
    }
    int8_t y = g_output->data.int8[0];
    return ((float)y - (float)g_output->params.zero_point) *
           g_output->params.scale;
}

extern "C" int l1_model_arena_used(void)
{
    return g_interpreter ? (int)g_interpreter->arena_used_bytes() : 0;
}
