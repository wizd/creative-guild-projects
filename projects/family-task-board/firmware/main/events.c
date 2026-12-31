#include "events.h"

#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"

static QueueHandle_t queue;

void events_init(void)
{
    queue = xQueueCreate(32, sizeof(event_t));
    configASSERT(queue);
}

void events_post(event_type_t type)
{
    event_t e = {.type = type};
    xQueueSend(queue, &e, portMAX_DELAY);
}

bool events_post_data(event_type_t type, char *data, size_t len)
{
    event_t e = {.type = type, .data = data, .len = len};
    return xQueueSend(queue, &e, pdMS_TO_TICKS(1000)) == pdTRUE;
}

bool events_receive(event_t *out, unsigned wait_ms)
{
    return xQueueReceive(queue, out, pdMS_TO_TICKS(wait_ms)) == pdTRUE;
}
