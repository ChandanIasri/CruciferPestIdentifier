
import onnx
import onnxruntime as ort

MODEL_PATH = "06-08_crucifers_3_Crops_pest.onnx"

print("\n" + "=" * 60)
print("ONNX MODEL INSPECTION")
print("=" * 60)

model = onnx.load(MODEL_PATH)

print("\n1. GENERAL INFORMATION")
print("Producer:", model.producer_name)
print("Producer version:", model.producer_version)
print("IR version:", model.ir_version)
print("Model version:", model.model_version)

print("\n2. MODEL METADATA")

for item in model.metadata_props:
    print(f"{item.key}: {item.value}")

print("\n3. ONNX RUNTIME SESSION")

session = ort.InferenceSession(
    MODEL_PATH,
    providers=["CPUExecutionProvider"]
)

print("\n4. INPUT TENSORS")

for item in session.get_inputs():
    print("Name:", item.name)
    print("Shape:", item.shape)
    print("Data type:", item.type)
    print("-" * 40)

print("\n5. OUTPUT TENSORS")

for item in session.get_outputs():
    print("Name:", item.name)
    print("Shape:", item.shape)
    print("Data type:", item.type)
    print("-" * 40)

print("\n6. INITIAL MODEL OPERATIONS")

for node in model.graph.node[:15]:
    print(node.op_type, node.name)

print("\n" + "=" * 60)
print("MODEL INSPECTION COMPLETED")
print("=" * 60)
