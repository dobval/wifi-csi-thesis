#ifndef L1_MOTION_MODEL_H
#define L1_MOTION_MODEL_H

#ifdef __cplusplus
extern "C" {
#endif

/* Initialise the TFLite Micro interpreter; returns 0 on success. */
int l1_model_init(void);

/* Run int8 inference on the 9 standardized-derived raw features.
 * Returns the motion probability in [0, 1], or a negative value on error. */
float l1_model_infer(const float features[9]);

/* Bytes used from the static tensor arena after allocation. */
int l1_model_arena_used(void);

#ifdef __cplusplus
}
#endif

#endif /* L1_MOTION_MODEL_H */
