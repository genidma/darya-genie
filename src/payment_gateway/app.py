import os
from fastapi import FastAPI, Request
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import uvicorn
import threading
import time

app = FastAPI()

# Global variables for ROS 2 node and publisher
ros_node: Node = None
publisher: rclpy.publisher.Publisher = None

def init_ros():
    global ros_node, publisher
    if not rclpy.ok():
        rclpy.init()
    ros_node = Node('payment_gateway_node')
    publisher = ros_node.create_publisher(String, 'genie/command', 10)
    # Spin the ROS node in a background thread
    def spin_node():
        while rclpy.ok():
            rclpy.spin_once(ros_node, timeout_sec=0.1)
            time.sleep(0.01)
    spin_thread = threading.Thread(target=spin_node, daemon=True)
    spin_thread.start()

@app.on_event("startup")
async def startup_event():
    init_ros()

@app.on_event("shutdown")
async def shutdown_event():
    global ros_node
    if ros_node is not None:
        ros_node.destroy_node()
    rclpy.shutdown()

def verify_transaction(transaction_data: dict) -> bool:
    """Verify an incoming webhook transaction.

    HONEST: unimplemented. Returns False (default-deny) until real provider
    verification (e.g. EasyPaisa signature/secret, amount reconciliation,
    replay/nonce protection, idempotency) is added. Never mark verified on
    an unverified payload.
    """
    return False


@app.post("/webhook/easypaisa")
async def easypaisa_webhook(request: Request):
    """
    Endpoint to receive transaction events from EasyPaisa.
    Placeholder for transaction verification.
    """
    # Real verification seam. HONEST: no real EasyPaisa provider/signature is
    # configured, so `verify_transaction` currently DEFAULT-DENIES (returns
    # False); nothing is marked verified and no payout/ROS message is emitted
    # until real provider verification (signature, amount, replay/nonce,
    # webhook auth, idempotency) is implemented. NOT a real payment path.
    transaction_data = await request.json()
    
    if verify_transaction(transaction_data):
        msg = String()
        msg.data = "TRANSACTION_VERIFIED: " + str(transaction_data.get('amount', '0')) + " PKR"
        publisher.publish(msg)
        return {"status": "success", "message": "Transaction processed and ROS 2 message published"}
    else:
        return {"status": "failure", "message": "Transaction verification failed"}

if __name__ == "__main__":
    uvicorn.run(app, host=os.environ.get("PAYMENT_GATEWAY_HOST", "127.0.0.1"), port=8000)  # default localhost; opt-in 0.0.0.0