from robocorp.tasks import task
from robocorp import browser
from RPA.HTTP import HTTP
from RPA.Tables import Tables
from RPA.PDF import PDF
from RPA.Archive import Archive
from robocorp import log
log.setup_log(output_log_level="info")

@task
def order_robots_from_RobotSpareBin():
    """
    Orders robots from RobotSpareBin Industries Inc.
    Saves the order HTML receipt as a PDF file.
    Saves the screenshot of the ordered robot.
    Embeds the screenshot of the robot to the PDF receipt.
    Creates ZIP archive of the receipts and the images.
    """
    open_robot_order_website()

    orders = get_orders()
    firsttime = True
    for order in orders:
        if firsttime:
            firsttime = False
        else:
            page = browser.page()
            page.click("button:text('ORDER ANOTHER ROBOT')", timeout=2000)
            close_annoying_modal()
        log.info(f"Order: {order}")
        fill_the_form(order)
    page = browser.page()
    page.click("button:text('ORDER ANOTHER ROBOT')", timeout=2000)
    archive_receipts()


def open_robot_order_website():
    # TODO: Implement your function here to open the robot order website
    browser.goto("https://robotsparebinindustries.com/#/robot-order")

    page = browser.page()
    # page.screenshot(path="output/robot-order-page.png")
    close_annoying_modal()

def get_orders():

    http = HTTP()
    http.download(url="https://robotsparebinindustries.com/orders.csv", overwrite=True, target_file="output/orders.csv")
    tables = Tables()
    orders = tables.read_table_from_csv(path="output/orders.csv", header=True)
    return orders

def fill_the_form(order):
    log.info(f"Filling the form for order: {order}")
    page = browser.page()
    page.select_option("#head", str(order["Head"]))
    page.click("#id-body-"+str(order["Body"]))
    page.fill("input[placeholder='Enter the part number for the legs']", str(order["Legs"]))
    page.fill("#address" , str(order["Address"]))

    # Keep clicking Order until we see the "Order Another Robot" button
    order_success = False
    while not order_success:
        page.click("button:text('ORDER')", timeout=2000)
        try:
            # Check if the "Order Another Robot" button exists
            element = page.query_selector("#order-another")
            order_success = element is not None
        except:
            # If there's an error checking, assume we need to try ordering again
            order_success = False
    pdf_path = store_receipt_as_pdf(order["Order number"])
    img_path = screenshot_robot(order["Order number"])
    embed_screenshot_to_receipt(pdf_path, img_path)

def close_annoying_modal():
    log.info("Closing annoying modal if it exists")
    page = browser.page()
    page. click("button:text('OK')", timeout=2000)
    log.info("annoying modal closed")

def store_receipt_as_pdf(order_number):
    pdf = PDF()
    page = browser.page()
    pdf_path = f"output/receipts/receipt-{order_number}.pdf"
    receipt_html = page.locator("#receipt").inner_html()
    pdf = PDF()
    pdf.html_to_pdf(receipt_html, pdf_path)
    log.info(f"Receipt stored as PDF: {pdf_path}")
    return pdf_path

def screenshot_robot(order_number):
    page = browser.page()
    img_path = f"output/screenshots/robot-{order_number}.png"
    robot_element = page.locator("#robot-preview-image")
    robot_element.screenshot(path=img_path)
    log.info(f"Robot screenshot saved: {img_path}")
    return img_path

def embed_screenshot_to_receipt(pdf_file, img_path):
    log.info(f"Embedding screenshot {img_path} to PDF receipt {pdf_file}")
    pdf_merger = PDF()
    pdf_merger.add_files_to_pdf(files=[pdf_file, img_path], target_document=pdf_file)
    log.info(f"Screenshot embedded to PDF receipt: {pdf_file}")

def archive_receipts():
    log.info("Archiving receipts and screenshots into output/robot_orders.zip")
    archive = Archive()
    archive.archive_folder_with_zip(folder="output/receipts", archive_name="output/robot_orders.zip")
    log.info("Archive created: output/robot_orders.zip")