"""
Genesis's neural brain: a small, from-scratch Transformer language
model. No external AI provider or API is used anywhere in this
package -- the network's weights are trained on whatever text corpus
you give it (see ``data/corpus/``) and, once trained, generate text
entirely offline.

Modules:
    tokenizer.py -- character-level tokenizer (no external vocab)
    model.py     -- the Transformer architecture itself
    train.py     -- CLI: trains the model on data/corpus/*.txt
    brain.py     -- runtime wrapper that loads trained weights and
                    generates replies; used by the Reasoning organ
"""
